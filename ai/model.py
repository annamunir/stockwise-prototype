import csv
import hashlib
import json
import pickle
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor

from config.settings import HORIZONS, MIN_DAYS, SEED


def series():
    out = {}
    with open("data/issues.csv") as f:
        for row in csv.DictReader(f):
            out.setdefault(row["item"], (row, []))[1].append(int(row["units"]))
    return [(k, r, np.asarray(y)) for k, (r, y) in out.items() if len(y) == 540]


def features(y, lead=7):
    t = len(y)
    return [
        *y[-7:],
        *[np.mean(y[-n:]) for n in (7, 14, 28, 90)],
        np.std(y[-28:]),
        np.mean(y[-14:]) - np.mean(y[-28:-14]),
        t % 7,
        np.sin(t * 2 * np.pi / 365),
        lead,
    ]


def estimates(y, h, model):
    mean = np.mean(y[-28:]) * h
    smooth = y[0]
    for n in y[1:]:
        smooth = 0.2 * n + 0.8 * smooth
    return {
        "Average": float(mean),
        "SES": float(smooth * h),
        "Boost": max(0.0, float(model.predict([features(y)])[0])),
    }


def bounds(p, q):
    delta = q * np.sqrt(p + 1)
    return max(0.0, float(p - delta)), float(p + delta)


def train():
    rows = series()
    bundle = {}
    for h in HORIZONS:
        pairs = [
            (features(y[:t]), sum(y[t : t + h]))
            for _, _, y in rows
            for t in range(MIN_DAYS, 361 - h, 3)
        ]
        x, target = zip(*pairs, strict=False)
        model = GradientBoostingRegressor(
            n_estimators=65, max_depth=3, random_state=SEED
        ).fit(x, target)
        residuals = {k: [] for k in ("Average", "SES", "Boost")}
        for _, _, y in rows:
            for t in range(360, 451 - h, 3):
                for name, p in estimates(y[:t], h, model).items():
                    residuals[name].append(abs(p - sum(y[t : t + h])) / np.sqrt(p + 1))
        bundle[h] = (
            model,
            {k: float(np.quantile(v, 0.8)) for k, v in residuals.items()},
        )
    return bundle


def save():
    b = train()
    raw = pickle.dumps(b)
    Path("ai/model.pkl").write_bytes(raw)
    Path("ai/version.json").write_text(
        json.dumps(
            dict(
                trained=datetime.now(UTC).isoformat(),
                sha=hashlib.sha256(raw).hexdigest(),
                metrics={h: q for h, (_, q) in b.items()},
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    save()
