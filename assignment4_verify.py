import csv
import json
import math
import statistics
from pathlib import Path

from ai.adapter import load, local
from ai.model import series

e = Path("evidence")
s = json.loads((e / "assignment4_summary.json").read_text())
a = list(csv.DictReader((e / "assignment4_results.csv").open()))
cases = json.loads((e / "assignment4_cases.json").read_text())
assert (
    len(a) == len({(r["test_case"], r["version"], r["run_number"]) for r in a}) == 270
)
assert len({c["id"] for c in cases}) == 30
assert load()[1]["sha"] == s["model_sha256"]
old = {tuple(y) for _, _, y in series()}
for c in cases:
    y = c["units"]
    h = c["horizon"]
    o = c["origin"]
    assert tuple(y) not in old and o + h <= len(y) == 540
    t = sum(y[o : o + h])
    y = y[:o]
    p = local(y, h)["prediction"]
    b = sum(y[-28:-14]) / 14
    m = sum(y[-14:]) / 14
    w = abs(m - b) / max(b, 1)
    w = min(0.25, w) if w >= 0.02 else 0
    for v, x in zip(
        ["V0", "V1", "V2"],
        [sum(y[-28:]) * h / 28, p, p * (1 - w) + w * h * max(0, m + h * (m - b) / 28)],
        strict=True,
    ):
        rows = [r for r in a if r["test_case"] == c["id"] and r["version"] == v]
        assert sorted(r["run_number"] for r in rows) == ["1", "2", "3"]
        for r in rows:
            assert (
                int(r["horizon"]) == h
                and float(r["actual"]) == t
                and r["category"] == c["category"]
            )
            assert (
                math.isclose(float(r["output"]), x)
                and int(r["pass"]) == (abs(x - t) <= (0.2 * t if t else 1))
                and float(r["response_time_ms"]) > 0
            )
for v in ["V0", "V1", "V2"]:
    for n in "321":
        rows = [r for r in a if r["version"] == v and r["run_number"] == n]
        assert s[v + "-R" + n + "-pass"] == sum(int(r["pass"]) for r in rows)
    for k in ("common", "rare", "difficult"):
        assert s[v + "-" + k + "-pass"] == sum(
            int(r["pass"]) for r in rows if r["category"] == k
        )
    times = [float(r["response_time_ms"]) for r in rows]
    assert s[v]["median_ms"] == statistics.median(times) and s[v]["max_ms"] == max(
        times
    )
    assert s[v]["consistent"] == 30 and math.isclose(
        s[v]["mae"],
        statistics.mean(abs(float(r["actual"]) - float(r["output"])) for r in rows),
    )
    print(v, sorted(r["test_case"] for r in rows if int(r["pass"])))
print("Verified 270 rows and summary")
