import time

import numpy as np
import pytest

from ai.adapter import ForecastAdapter, load, local, local_v2
from ai.model import trend_adjusted_prediction
from business.rules import valid
from business.service import run
from test_suite import env as env


@pytest.mark.parametrize(
    "history,horizon",
    [
        ([20.0] * 540, 7),
        ([20.0] * 540, 14),
        ([20.0] * 540, 30),
        ([float(i % 5) for i in range(540)], 7),
    ],
)
def test_tc40_boundary_values(history, horizon):
    bundle, _ = load()
    model, _ = bundle[horizon]
    prediction = trend_adjusted_prediction(np.asarray(history), horizon, model)
    print("TC-40", horizon, history[:3], prediction)
    assert np.isfinite(prediction)
    assert prediction >= 0


def test_tc41_invalid_input():
    with pytest.raises(ValueError, match="Invalid forecast"):
        local_v2([-1] * 90, 7)
    print("TC-41 negative history rejected")
    assert (
        valid(
            {
                "prediction": True,
                "low": 0,
                "high": 1,
                "confidence": 0.5,
                "version": "v",
            }
        )
        is False
    )


def test_tc42_malformed_output():
    adapter = ForecastAdapter(lambda y, h: {"prediction": "large"})
    result, status = adapter.predict([1] * 540, 30)
    assert result is None
    print("TC-42", result, status)
    assert status == "Malformed output"


def test_tc43_timeout_fallback(env):
    def slow(y, h):
        time.sleep(0.25)
        return {
            "prediction": 50.0,
            "low": 40.0,
            "high": 60.0,
            "confidence": 0.65,
            "version": "slow",
        }

    adapter = ForecastAdapter(slow, timeout=0.04)
    _, _, db = env
    row = db.execute(
        "select * from planning where item='SK01' and wh='Main'"
    ).fetchone()
    rid = run(db, row, {"days": "30"}, adapter)
    actual = tuple(
        db.execute(
            "select quality,version,prediction,qty from forecast_result where id=?",
            (rid,),
        ).fetchone()
    )
    print("TC-43", actual)
    assert actual == ("Timeout", "Fixed", None, 56)


def test_tc44_v2_trend_change():
    bundle, _ = load()
    model, _ = bundle[30]
    history = np.concatenate([np.full(510, 20.0), np.linspace(20, 40, 30)])
    prediction = trend_adjusted_prediction(history, 30, model)
    base = local(history, 30)["prediction"]
    expected = 0.75 * base + 0.25 * 30 * (history[-14:].mean() + 15 * 20 / 29)
    print("TC-44", base, prediction)
    assert prediction == pytest.approx(expected)
    assert prediction != base
    for recent in [101, 102]:
        y = [100] * 526 + [recent] * 14
        base = local(y, 7)["prediction"]
        adjusted = local_v2(y, 7)["prediction"]
        print("TC-40 threshold", recent, base, adjusted)
        expected = base if recent == 101 else 0.98 * base + 0.02 * 7 * 102.5
        assert adjusted == pytest.approx(expected)
