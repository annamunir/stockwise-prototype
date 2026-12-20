import csv
import json
import time
from pathlib import Path
from statistics import median

import numpy as np

from ai.adapter import load, local, local_v2

SEED = 425

E = Path("evidence")
E.mkdir(exist_ok=True)


def generate_test_cases():
    rng = np.random.default_rng(SEED)
    cases = []
    for i in range(15):
        length = 540
        day = np.arange(length)
        level = 20 + i
        if i % 3 == 0:
            y = level + 2.5 * np.sin(2 * np.pi * day / 30)
        elif i % 3 == 1:
            y = level + 0.04 * day
        else:
            y = np.full(length, level, dtype=float)
        y = np.maximum(0, y + rng.normal(0, 1.5, length))
        h = (7, 14, 30)[i % 3]
        origin = 510 - i
        cases.append(("common", f"C{i + 1:02}", y, origin, h))

    for i in range(10):
        length = 540
        y = np.zeros(length)
        burst_level = 45 + i * 4
        for d in range(length):
            if rng.random() < (0.12 if i < 5 else 0.22):
                y[d] = rng.integers(1, burst_level)
        h = (7, 14, 30)[i % 3]
        origin = min(520 - i, length - h)
        cases.append(("rare", f"R{i + 1:02}", y, origin, h))

    for i in range(5):
        length = 540
        day = np.arange(length)
        if i == 0:
            y = 25 + 0.03 * day
            y[465:472] += 55
        elif i == 1:
            y = 30 + 4 * np.sin(2 * np.pi * day / 45)
            y[490:] = y[490:] * 0.35
        elif i == 2:
            y = rng.normal(35, 12, length)
        elif i == 3:
            y = 20 + np.where(day % 30 < 5, 90, 0)
        else:
            y = np.full(length, 45.0)
            y[480:] = 15
        h = (30, 14, 7, 30, 14)[i]
        origin = 500 + i
        cases.append(("difficult", f"D{i + 1:02}", np.maximum(0, y), origin, h))
    return cases


def main():
    _, meta = load()
    rows = []
    case_list = generate_test_cases()

    case_list = [
        (c, k, np.rint(y).astype(int).tolist(), o, h) for c, k, y, o, h in case_list
    ]
    (E / "assignment4_cases.json").write_text(
        json.dumps(
            [
                dict(category=c, id=k, units=y, origin=o, horizon=h)
                for c, k, y, o, h in case_list
            ]
        )
    )
    for category, case_id, history, origin, h in case_list:
        y = history[:origin]
        actual = float(np.sum(history[origin : origin + h]))
        assert len(history[origin : origin + h]) == h

        for run in range(1, 4):
            started = time.perf_counter()
            mean_prediction = float(np.mean(y[-28:]) * h)
            v0_ms = (time.perf_counter() - started) * 1000
            started = time.perf_counter()
            v1 = local(y, h)
            v1_ms = (time.perf_counter() - started) * 1000

            started = time.perf_counter()
            v2 = local_v2(y, h)
            v2_ms = (time.perf_counter() - started) * 1000

            for version, output, response_ms in (
                ("V0", {"prediction": mean_prediction}, v0_ms),
                ("V1", v1, v1_ms),
                ("V2", v2, v2_ms),
            ):
                prediction = float(output["prediction"])
                if actual == 0:
                    passed = abs(prediction - actual) <= 1.0
                else:
                    passed = abs(prediction - actual) / actual <= 0.20
                rows.append(
                    {
                        "test_case": case_id,
                        "category": category,
                        "version": version,
                        "run_number": run,
                        "horizon": h,
                        "actual": round(actual, 3),
                        "output": prediction,
                        "pass": int(passed),
                        "response_time_ms": round(response_ms, 6),
                    }
                )

    with (E / "assignment4_results.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    summary = {}
    for version in ("V0", "V1", "V2"):
        for run in range(1, 4):
            subset = [
                r for r in rows if r["version"] == version and r["run_number"] == run
            ]
            summary[f"{version}-R{run}-pass"] = sum(r["pass"] for r in subset)
        for category in ("common", "rare", "difficult"):
            subset = [
                r
                for r in rows
                if r["version"] == version
                and r["category"] == category
                and r["run_number"] == 1
            ]
            summary[f"{version}-{category}-pass"] = sum(r["pass"] for r in subset)
        first = [r for r in rows if r["version"] == version and r["run_number"] == 1]
        times = [r["response_time_ms"] for r in first]
        summary[version] = dict(
            mae=sum(abs(r["actual"] - r["output"]) for r in first) / len(first),
            median_ms=median(times),
            max_ms=max(times),
            consistent=sum(
                len(
                    {
                        r["pass"]
                        for r in rows
                        if r["version"] == version and r["test_case"] == a["test_case"]
                    }
                )
                == 1
                for a in first
            ),
        )
    summary["model_sha256"] = meta["sha"]
    (E / "assignment4_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
