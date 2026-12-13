import csv
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from ai.adapter import ForecastAdapter, mock
from app import create
from business.rules import fixed, horizon, number
from business.service import run
from data.store import cleanup, connect, history

E = Path("evidence")


@pytest.fixture
def env(tmp_path):
    path = tmp_path / "demo.db"
    app = create(path, "mock")
    db = connect(path)
    yield app, app.test_client(), db
    db.close()


def check(i, actual, expected):
    print(f"TC-{i:02} {actual}", flush=True)
    assert actual == expected


@pytest.mark.parametrize("i", [1, 2, 3, 4, 5, 6])
def test_inputs(i):
    if i == 1:
        check(i, horizon({"days": "14"}), 14)
    elif i == 4:
        for x in [0, 10001]:
            with pytest.raises(ValueError):
                number(x)
        check(i, [number(1), number(10000)], [1, 10000])
    elif i == 6:
        check(
            i,
            [fixed(dict(projected=10, level=10, batch=20)) for _ in range(10)],
            [20] * 10,
        )
    else:
        with pytest.raises(ValueError) as exc:
            horizon({2: {}, 3: {"days": "x"}, 5: {"days": "<script>" + "a" * 500}}[i])
        check(
            i,
            str(exc.value),
            "Missing days" if i == 2 else "Expected whole units from 1 to 10000",
        )


def fail(y, h):
    raise ConnectionError()


def slow(y, h):
    time.sleep(0.25)
    return mock(y, h)


@pytest.mark.parametrize(
    "i", [7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 29, 30]
)
def test_flow(env, i):
    app, c, db = env

    def one(table):
        return db.execute("select * from " + table + " order by rowid desc").fetchone()

    def provider(y, h):
        if i == 25:
            raise PermissionError("simulated credential")
        if i == 11:
            return {}
        if i == 7 or i == 23:
            return dict(mock(y, h), prediction=-9)
        return dict(mock(y, h), confidence={13: 0.55, 29: 0.60}.get(i, 0.65))

    if i == 9:
        r, s = ForecastAdapter("mock").predict([1] * 90, 7)
        check(
            i,
            (r["prediction"], r["version"], r["confidence"], r["latency"] >= 0),
            (50, "mock", 0.65, True),
        )
        return
    if i == 10:
        c.post("/run/SK01/Main", data={"days": 14})
        assert one("forecast_result")["version"] == "mock"
    app.config["ADAPTER"] = ForecastAdapter(
        {8: "off", 10: "local", 14: slow, 20: fail, 21: slow}.get(i, provider),
        0.04 if i in (14, 21) else 2,
    )
    if i in (22, 24):
        fields = {} if i == 22 else {"days": 7, "customer": "private"}
        with pytest.raises(ValueError):
            run(
                db,
                db.execute("select * from planning limit 1").fetchone(),
                fields,
                None,
            )
        check(
            i,
            (one("forecast_run_log")["status"], one("forecast_result")),
            ("Invalid input", None),
        )
        return
    before = [tuple(r) for r in db.execute("select * from planning")]
    res = c.post(
        "/run/SK25/Main" if i == 30 else "/run/SK01/Main",
        data={"days": 30},
        follow_redirects=True,
    )
    r = one("forecast_result")
    log = one("forecast_run_log")
    assert res.status_code == 200 and not one("material_request")
    if i in [7, 8, 11, 13, 14, 20, 21, 23, 25, 30]:
        status = {
            7: "Invalid output",
            8: "AI disabled",
            11: "Malformed output",
            13: "Low confidence",
            14: "Timeout",
            20: "AI unavailable",
            21: "Timeout",
            23: "Invalid output",
            25: "AI unavailable",
            30: "Insufficient history",
        }[i]
        check(
            i,
            (log["status"], r["prediction"], r["qty"], b"Pending review" in res.data),
            (status, None, 56, True),
        )
        assert (
            status.encode() in res.data and "simulated credential" not in log["detail"]
        )
        if i in [14, 21]:
            assert log["duration_ms"] < 250
        if i == 8:
            assert (
                c.post("/review/1", data={"action": "Accept"}).status_code == 302
                and one("material_request_item")["qty"] == 56
            )
    elif i == 10:
        check(i, json.loads(log["detail"])["version"][:3], "GB-")
    elif i in (12, 29):
        check(
            i,
            (r["confidence"], r["quality"], b"Pending review" in res.data),
            (0.65 if i == 12 else 0.6, "AI-generated", True),
        )
    elif i == 16:
        check(
            i,
            (
                r["item"],
                r["wh"],
                r["prediction"],
                r["confidence"],
                r["version"],
                bool(r["created"]),
            ),
            ("SK01", "Main", 50, 0.65, "mock", True),
        )
    elif i == 17:
        print(dict(log))
        check(
            i,
            (
                log["forecast_id"],
                log["duration_ms"] >= 0,
                set(["prediction", "confidence", "version", "item"])
                <= json.loads(log["detail"]).keys(),
                bool(re.search("password|customer|secret", log["detail"])),
            ),
            (1, True, True, False),
        )
    elif i == 18:
        c.post("/review/1", data={"action": "Accept"})
        c.post("/run/SK02/North", data={"days": 7})
        c.post("/review/2", data={"action": "Edit", "qty": 33})
        check(
            i,
            [
                tuple(x)
                for x in db.execute(
                    "select decision,approved_qty,user_id from forecast_feedback where created is not null"
                )
            ],
            [("Accept", 46, "manager-01"), ("Edit", 33, "manager-01")],
        )
    elif i == 19:
        check(
            i, before == [tuple(r) for r in db.execute("select * from planning")], True
        )


@pytest.mark.parametrize("i", [26, 27, 28, 31, 32, 34])
def test_real(env, i):
    app, c, db = env
    app.config["ADAPTER"] = ForecastAdapter("local")

    def call(n):
        start = time.perf_counter()
        resp = app.test_client().post(
            "/run/SK01/Main",
            data={"days": "030" if n == -1 else "30"},
            follow_redirects=True,
        )
        assert resp.status_code == 200
        return round((time.perf_counter() - start) * 1000, 3)

    if i == 34:
        app.config["ROLE"] = "viewer"
        check(
            i,
            [
                c.get("/logs").status_code,
                c.post("/review/1").status_code,
                db.execute("select count(*) from forecast_run_log").fetchone()[0],
            ],
            [403, 403, 2],
        )
    elif i == 28:
        for n in [89, 90, 540]:
            db.execute(
                'update stock_ledger_entry set cancelled=(rowid>?) where item="SK01"',
                (n,),
            )
            db.commit()
            call(0)
        check(
            i,
            [r[0] for r in db.execute("select quality from forecast_result")],
            ["Insufficient history", "AI-generated", "AI-generated"],
        )
    else:
        if i == 32:
            with ThreadPoolExecutor(5) as pool:
                times = list(pool.map(call, range(10)))
        else:
            times = [call(n) for n in ({26: range(10), 27: [0, -1], 31: range(100)}[i])]
        rows = db.execute("select id,prediction from forecast_result").fetchall()
        if i == 31:
            print(times)
            (E / "latency.json").write_text(json.dumps(times))
            assert sum(t <= 2000 for t in times) >= 95
        check(
            i,
            (
                len({r[0] for r in rows}),
                len({r[1] for r in rows}),
                sum(r[1] is None for r in rows),
            ),
            (len(times), 1, 0),
        )


def test_scan():
    paths = [
        p
        for p in Path(".").rglob("*.py")
        if not set(p.parts) & {".venv", "work", ".git"}
    ]
    hits = [
        p.name
        for p in paths
        if re.search(
            r'(?i)(?:password|api_key|secret_key)\s*=\s*["\x27][^"\x27]+',
            p.read_text(encoding="utf-8-sig"),
        )
    ]
    print(len(paths), "Python files. Git history unavailable.")
    check(33, hits, [])


def test_evaluation():
    rows = list(csv.DictReader((E / "cases.csv").open()))

    def keys(m):
        return {(r["item"], r["day"], r["h"]) for r in rows if r["method"] == m}

    assert keys("Boost") == keys("Average") == keys("SES")
    check(38, len(rows), 24 * (84 + 77 + 61) * 3)
    check(
        39, (E / "metrics1.csv").read_bytes() == (E / "metrics2.csv").read_bytes(), True
    )


def test_extra(env):
    app, c, db = env
    assert c.get("/item/SK01/North").status_code == 404
    assert c.post("/run/SK01/Main", data={}).status_code == 400
    for _i in range(2):
        c.post("/run/SK01/Main", data={"days": 7})
    assert c.post("/review/1", data={"action": "Edit", "qty": -1}).status_code == 400
    assert (
        c.post(
            "/review/1", data={"action": "Accept"}, follow_redirects=True
        ).status_code
        == 200
    )
    assert c.post("/review/1", data={"action": "Accept"}).status_code == 400
    assert c.post("/review/2", data={"action": "Accept"}).status_code == 400
    db.execute("update forecast_result set created=datetime('now','-91 days')")
    cleanup(db)
    assert db.execute("select forecast_id from forecast_feedback").fetchone()[0] is None
    row = db.execute("select * from planning limit 1").fetchone()
    db.execute("update stock_ledger_entry set uom='bad' where rowid=3")
    assert history(db, row)[1] == "Invalid units"
    db.execute("update stock_ledger_entry set cancelled=1 where rowid=3")
    assert history(db, row)[1] == "Missing dates"
