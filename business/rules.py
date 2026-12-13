import math

from config.settings import HORIZONS


def number(value):
    if not str(value).isdecimal() or not 1 <= int(value) <= 10000:
        raise ValueError("Expected whole units from 1 to 10000")
    return int(value)


def horizon(fields):
    if set(fields) - {"days", "mode"}:
        raise ValueError("Unexpected fields")
    if "days" not in fields:
        raise ValueError("Missing days")
    h = number(fields["days"])
    if h not in HORIZONS:
        raise ValueError("Choose 7, 14 or 30 days")
    return h


def fixed(row):
    return row["batch"] if row["projected"] <= row["level"] else 0


def suggestion(row, p):
    return max(0, math.ceil(p + row["safety"] - row["projected"]))


def valid(result):
    # bool is an int subclass, but it is never a valid demand value.
    for key in ("low", "high", "prediction", "confidence"):
        if type(result[key]) not in (int, float):
            return False
    if not isinstance(result["version"], str) or len(result["version"]) > 64:
        return False
    return (
        0 <= result["low"] <= result["prediction"] <= result["high"] <= 10000
        and 0 <= result["confidence"] <= 1
        and bool(result["version"])
    )
