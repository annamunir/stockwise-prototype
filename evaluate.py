import csv
import json
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import psutil

from ai.model import bounds, estimates, series, train
from business.rules import fixed, suggestion

E = Path("evidence")


def write(name, rows):
    with (E / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def backtest(b):
    cases = []
    for k, r, y in series():
        for h, (model, quantiles) in b.items():
            # Naive comparison uses consecutive, non-overlapping horizon totals.
            totals = np.convolve(y[:360], np.ones(h), "valid")
            scale = np.mean(abs(totals[h:] - totals[:-h]))
            for t in range(450, 541 - h):
                actual = int(sum(y[t : t + h]))
                for name, p in estimates(y[:t], h, model).items():
                    lo, hi = bounds(p, quantiles[name])
                    err = p - actual
                    cases.append(
                        dict(
                            item=k,
                            group=r["group"],
                            day=t,
                            h=h,
                            method=name,
                            actual=actual,
                            p=p,
                            low=lo,
                            high=hi,
                            bias=err,
                            mae=abs(err),
                            mase=abs(err) / scale,
                            coverage=int(lo <= actual <= hi),
                        )
                    )
    return cases


def summarize(cases):
    groups = defaultdict(list)
    for c in cases:
        for tag in [
            "all",
            str(c["h"]),
            c["group"],
            "rare cases" if c["group"] == "rare" else "common",
        ]:
            groups[tag, c["method"]].append(c)
    return [
        dict(
            segment=g,
            method=m,
            n=len(rows),
            **{
                key: round(float(np.mean([r[key] for r in rows])), 4)
                for key in ["mae", "mase", "bias", "coverage"]
            },
        )
        for (g, m), rows in groups.items()
    ]


def simulate(cases):
    predictions = {
        (c["item"], c["method"], c["day"]): c["p"] for c in cases if c["h"] == 7
    }
    output = []
    for method in ["Fixed", "Average", "SES", "Boost"]:
        stockouts = held = excess = orders = changes = lost = 0
        for k, r, y in series():
            row = {key: int(r[key]) for key in ["level", "batch", "safety"]}
            stock = row["level"]
            arrivals = defaultdict(int)
            for t in range(450, 540):
                stock += arrivals.pop(t, 0)
                row["projected"] = stock + sum(arrivals.values())
                if t <= 533:
                    base = fixed(row)
                    qty = (
                        base
                        if method == "Fixed"
                        else suggestion(row, predictions[k, method, t])
                    )
                    changes += int(qty != base)
                    orders += int(qty > 0)
                    arrivals[t + 7] += qty
                lost += max(0, int(y[t]) - stock)
                stockouts += int(stock < y[t])
                stock = max(0, stock - int(y[t]))
                held += stock
                excess += max(0, stock - row["level"])
        output.append(
            dict(
                method=method,
                stockouts=stockouts,
                held=round(held / 2160, 2),
                excess=round(excess / 2160, 2),
                orders=orders,
                changes=changes,
                lost=lost,
            )
        )
    return output


if __name__ == "__main__":
    start = time.perf_counter()
    for i in (1, 2):
        cases = backtest(train())
        scores = summarize(cases)
        write(f"metrics{i}.csv", scores)
        if i == 1:
            write("cases.csv", cases)
            write("inventory.csv", simulate(cases))
            errors = []
            for g in ["steady", "trend", "seasonal", "rare", "steady"]:
                options = [
                    c
                    for c in cases
                    if c["group"] == g
                    and c["method"] == "Boost"
                    and c["item"] not in [e["item"] for e in errors]
                ]
                errors.append(max(options, key=lambda c: c["mae"]))
            write("errors.csv", errors)
        print(i, scores[:3], flush=True)
    (E / "resources.json").write_text(
        json.dumps(
            dict(
                seconds=time.perf_counter() - start,
                rss_mb=psutil.Process().memory_info().rss / 1e6,
            )
        )
    )
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
    for ax, key in zip(axes, ["mase", "coverage"], strict=False):
        for j, m in enumerate(["Average", "SES", "Boost"]):
            ax.bar(
                np.arange(3) + 0.24 * j,
                [
                    next(
                        r[key]
                        for r in scores
                        if r["method"] == m and r["segment"] == str(h)
                    )
                    for h in (7, 14, 30)
                ],
                width=0.23,
                label=m,
                color=["#30425d", "#32a18a", "#3375e2"][j],
            )
        ax.set_xticks(np.arange(3) + 0.24, ["7 days", "14 days", "30 days"])
        ax.set_title(key.upper())
    axes[1].axhline(0.8, color="black", ls=":")
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(E / "metrics.png", dpi=165)
