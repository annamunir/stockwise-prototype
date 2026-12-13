import csv
import sqlite3
from datetime import date

from config.settings import MIN_DAYS

SCHEMA = """
create table warehouse(wh text primary key,company text);
create table item(item text primary key,name text,uom text,lead int,safety int,active int);
create table item_reorder(item references item,wh references warehouse,level int,batch int,primary key(item,wh));
create table bin(item references item,wh references warehouse,actual int,projected int,primary key(item,wh));
create table stock_ledger_entry(item references item,wh references warehouse,day text,units int,uom text,kind text,cancelled int,primary key(item,wh,day,kind));
create table material_request(id integer primary key,created default current_timestamp,status text default 'Draft',kind text default 'Purchase');
create table material_request_item(parent references material_request,item references item,wh references warehouse,qty int check(qty between 1 and 10000));
create table model_version(version text primary key,algorithm text,trained text,metrics text,status text);
create table forecast_result(id integer primary key autoincrement,item references item,wh references warehouse,days int,version references model_version,prediction real,low real,high real,confidence real,quality text,qty int,projected int,created default current_timestamp);
create table forecast_feedback(id integer primary key,forecast_id references forecast_result on delete set null,user_id text,decision text,approved_qty int,reason text,request_id unique references material_request,created default current_timestamp);
create table forecast_run_log(id integer primary key autoincrement,forecast_id references forecast_result on delete set null,status text,duration_ms real,detail text,started default current_timestamp);
create view planning as select * from item join item_reorder using(item) join bin using(item,wh);
"""


def connect(path):
    db = sqlite3.connect(path, timeout=8)
    db.row_factory = sqlite3.Row
    db.execute("pragma foreign_keys=on")
    return db


def init(db):
    if not db.execute("select 1 from sqlite_master where name='item'").fetchone():
        db.executescript(SCHEMA)
        with open("data/issues.csv") as f:
            for i, w, d, n, g, lead, s, a, b, p in csv.reader(list(f)[1:]):
                db.execute("insert or ignore into warehouse values(?,'Demo')", (w,))
                db.execute(
                    "insert or ignore into item values(?,?, 'Unit',?,?,1)",
                    (i, g.title() + " supply", lead, s),
                )
                db.execute(
                    "insert or ignore into item_reorder values(?,?,?,?)", (i, w, a, b)
                )
                db.execute("insert or ignore into bin values(?,?,?,?)", (i, w, p, p))
                db.execute(
                    "insert into stock_ledger_entry values(?,?,?,?,'Unit','issue',0)",
                    (i, w, d, n),
                )
    cleanup(db)


def cleanup(db):
    for table, field, days in [
        ("forecast_run_log", "started", 30),
        ("forecast_result", "created", 90),
        ("forecast_feedback", "created", 180),
    ]:
        db.execute(
            f"delete from {table} where {field}<=datetime('now',?)", (f"-{days} days",)
        )
    db.commit()


def history(db, row):
    records = db.execute(
        "select day,units,uom from stock_ledger_entry where item=? and wh=? and kind='issue' and cancelled=0 order by day",
        (row["item"], row["wh"]),
    ).fetchall()
    if len(records) < MIN_DAYS:
        return [], "Insufficient history"
    if any(n < 0 or u != row["uom"] for d, n, u in records):
        return [], "Invalid units"
    if (
        date.fromisoformat(records[-1][0]) - date.fromisoformat(records[0][0])
    ).days + 1 != len(records):
        return [], "Missing dates"
    return [n for d, n, u in records], "Complete"


def log(db, status, detail="", rid=None, ms=0):
    db.execute(
        "insert into forecast_run_log(forecast_id,status,duration_ms,detail) values(?,?,?,?)",
        (rid, status, ms, detail),
    )
    db.commit()
