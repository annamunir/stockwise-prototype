import csv
from datetime import date, timedelta

import numpy as np

from config.settings import SEED


def generate():
    rng = np.random.default_rng(SEED)
    with open("data/issues.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "item",
                "warehouse",
                "date",
                "units",
                "group",
                "lead",
                "safety",
                "level",
                "batch",
                "projected",
            ]
        )
        for i in range(25):
            group = ["steady", "seasonal", "trend", "rare"][i // 6] if i < 24 else "new"
            rate = 4 + i % 6 * 2
            for t in range(540 if i < 24 else 42):
                m = {
                    "steady": 1,
                    "seasonal": 1 + 0.55 * np.sin(t * 2 * np.pi / 90),
                    "trend": 0.65 + t / 650,
                    "rare": int(rng.random() < 0.14),
                    "new": 1,
                }[group]
                n = rng.poisson(rate * m * (0.7 if t % 7 >= 5 else 1))
                if i == 3 and 465 <= t < 472:
                    n += 40
                w.writerow(
                    [
                        f"SK{i + 1:02}",
                        ("Main", "North")[i % 2],
                        date(2025, 1, 6) + timedelta(days=t),
                        n,
                        group,
                        7,
                        rate * 2,
                        rate * 9,
                        rate * 14,
                        rate * 3,
                    ]
                )


if __name__ == "__main__":
    generate()
