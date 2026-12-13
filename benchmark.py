import json
import statistics
import time
from pathlib import Path

import psutil

from ai.adapter import load
from ai.model import features, series
from business.rules import fixed


def smooth(y):
    level = y[0]
    for n in y[1:]:
        level = 0.2 * n + 0.8 * level
    return level * 7


def main():
    model = load()[0][7][0]
    rows = series()
    tasks = {
        "Fixed": lambda y, r: fixed(r),
        "Average": lambda y, r: y[-28:].mean() * 7,
        "SES": lambda y, r: smooth(y),
        "Boost": lambda y, r: model.predict([features(y)])[0],
    }
    out = {}
    for name, fn in tasks.items():
        durations = []
        for t in range(450, 534):
            for _, row, y in rows:
                r = {k: int(row[k]) for k in ["level", "batch", "projected"]}
                a = y[:t]
                start = time.perf_counter_ns()
                fn(a, r)
                durations.append((time.perf_counter_ns() - start) / 1000)
        out[name] = {
            "n": len(durations),
            "mean_us": statistics.mean(durations),
            "median_us": statistics.median(durations),
            "rss_mb": psutil.Process().memory_info().rss / 1e6,
        }
    Path("evidence/benchmark.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
