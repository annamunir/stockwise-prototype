import json
import re
import time

from business.rules import fixed, horizon, number, suggestion
from data.store import history, log


def run(db, row, fields, adapter):
    start = time.perf_counter()
    try:
        h = horizon(fields)
    except ValueError:
        log(db, "Invalid input")
        raise
    y, status = history(db, row)
    r = None
    if fields.get("mode") == "rules":
        status = "Selected fixed rules"
    elif y:
        r, status = adapter.predict(y, h)
    result = r or dict(
        prediction=None, low=None, high=None, confidence=None, version="Fixed"
    )
    qty = suggestion(row, result["prediction"]) if r else fixed(row)
    db.execute(
        "insert or ignore into model_version values(?,?,?,?,?)",
        (
            result["version"],
            "Gradient boosting"
            if r and result["version"].startswith("GB-")
            else result["version"],
            result.get("trained"),
            json.dumps(result.get("metrics", {})),
            "active",
        ),
    )
    rid = db.execute(
        "insert into forecast_result(item,wh,days,version,prediction,low,high,confidence,quality,qty,projected) values(?,?,?,?,?,?,?,?,?,?,?)",
        (
            row["item"],
            row["wh"],
            h,
            result["version"],
            result["prediction"],
            result["low"],
            result["high"],
            result["confidence"],
            status,
            qty,
            row["projected"],
        ),
    ).lastrowid
    log(
        db,
        status,
        json.dumps(
            dict(
                item=row["item"],
                wh=row["wh"],
                days=h,
                records=len(y),
                qty=qty,
                **result,
            )
        ),
        rid,
        round((time.perf_counter() - start) * 1000, 3),
    )
    return rid


def review(db, rid, form):
    db.execute("begin immediate")
    r = db.execute("select * from forecast_result where id=?", (rid,)).fetchone()
    if (
        not r
        or db.execute(
            "select 1 from forecast_feedback where forecast_id=?", (rid,)
        ).fetchone()
    ):
        raise ValueError("Already reviewed or expired")
    decision = form.get("action")
    reason = form.get("reason", "")
    if decision not in ("Accept", "Edit", "Reject", "Regenerate") or not re.fullmatch(
        r"[\w .,!?-]{0,160}", reason
    ):
        raise ValueError("Check decision or reason")
    qty = req = None
    if decision in ("Accept", "Edit"):
        check_current(db, r)
        qty = number(r["qty"] if decision == "Accept" else form.get("qty"))
        req = db.execute("insert into material_request default values").lastrowid
        db.execute(
            "insert into material_request_item values(?,?,?,?)",
            (req, r["item"], r["wh"], qty),
        )
    db.execute(
        "insert into forecast_feedback(forecast_id,user_id,decision,approved_qty,reason,request_id) values(?,'manager-01',?,?,?,?)",
        (rid, decision, qty, reason, req),
    )
    db.commit()
    return req


def check_current(db, r):
    row = db.execute(
        "select * from planning where item=? and wh=?", (r["item"], r["wh"])
    ).fetchone()
    if not row or not row["active"] or row["projected"] != r["projected"]:
        raise ValueError("Stock changed. Run again.")
    if r["prediction"] is None and fixed(row) != r["qty"]:
        raise ValueError("Rules changed. Run again.")
    if db.execute(
        "select 1 from material_request_item m join material_request d on m.parent=d.id where item=? and wh=? and status='Draft'",
        (r["item"], r["wh"]),
    ).fetchone():
        raise ValueError("An open draft already exists")
