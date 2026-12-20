import hashlib
import json
import pickle
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from functools import lru_cache
from pathlib import Path

import numpy as np

from business.rules import valid
from config.settings import THRESHOLD, TIMEOUT

pool = ThreadPoolExecutor(4)


@lru_cache
def load():
    meta = json.loads(Path("ai/version.json").read_text())
    raw = Path("ai/model.pkl").read_bytes()
    if hashlib.sha256(raw).hexdigest() != meta["sha"]:
        raise ValueError("Checksum")
    return pickle.loads(raw), meta


def local(y, h):
    from ai.model import bounds, features

    bundle, meta = load()
    model, q = bundle[h]
    p = max(0.0, float(model.predict([features(y)])[0]))
    lo, hi = bounds(p, q["Boost"])
    return dict(
        prediction=p,
        low=lo,
        high=hi,
        confidence=p / (p + hi - lo + 1),
        version="GB-" + meta["sha"][:10],
        trained=meta["trained"],
        metrics=meta["metrics"],
    )


def local_v2(y, h):
    from ai.model import bounds, trend_adjusted_prediction

    bundle, meta = load()
    model, q = bundle[h]
    p = trend_adjusted_prediction(np.asarray(y), h, model)
    lo, hi = bounds(p, q["Boost"])
    return dict(
        prediction=p,
        low=lo,
        high=hi,
        confidence=p / (p + hi - lo + 1),
        version="GB-A4-" + meta["sha"][:10],
        trained=meta["trained"],
        metrics=meta["metrics"],
    )


def mock(y, h):
    return dict(prediction=50, low=40, high=60, confidence=0.65, version="mock")


class ForecastAdapter:
    def __init__(self, provider, timeout=TIMEOUT):
        self.fn = {"local": local, "local_v2": local_v2, "mock": mock}.get(
            provider, provider if callable(provider) else None
        )
        self.timeout = timeout
        if provider in ("local", "local_v2"):
            try:
                load()
            except Exception:
                # Retry at prediction time so the workflow can fall back.
                pass

    def predict(self, y, h):
        if not self.fn:
            return None, "AI disabled"
        start = time.perf_counter()
        job = pool.submit(self.fn, y, h)
        try:
            r = job.result(timeout=self.timeout)
            if not valid(r):
                return None, "Invalid output"
            if r["confidence"] < THRESHOLD:
                return None, "Low confidence"
            return dict(r, latency=(time.perf_counter() - start) * 1000), "AI-generated"
        except TimeoutError:
            job.cancel()
            return None, "Timeout"
        except (TypeError, ValueError, KeyError):
            return None, "Malformed output"
        except Exception:
            return None, "AI unavailable"
