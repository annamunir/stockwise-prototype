from flask import Flask, abort, g, redirect, render_template, request

from ai.adapter import ForecastAdapter
from business.rules import fixed, number
from business.service import review, run
from config import settings
from data.store import connect, history, init, log


def create(path=settings.DB, provider=settings.PROVIDER):
    app = Flask(__name__)
    app.config.update(
        ROLE=settings.ROLE, ADAPTER=ForecastAdapter(provider), MAX_CONTENT_LENGTH=4096
    )
    db = connect(path)
    init(db)
    db.close()

    @app.before_request
    def authorize():
        if request.endpoint == "static":
            return
        g.db = connect(path)
        if app.config["ROLE"] != "manager" or (
            request.method == "POST"
            and request.headers.get("Sec-Fetch-Site") == "cross-site"
        ):
            log(g.db, "Access denied")
            abort(403)

    @app.teardown_request
    def close(error):
        if "db" in g:
            g.db.close()

    @app.errorhandler(ValueError)
    def invalid(e):
        return render_template(
            "page.html", title="Check your input", message=str(e)
        ), 400

    def one(sql, *params):
        return g.db.execute(sql, params).fetchone() or abort(404)

    @app.route("/")
    def index():
        return render_template(
            "page.html",
            title="Stock Planning Overview",
            rows=g.db.execute(
                "select * from planning where active order by item"
            ).fetchall(),
            queue=g.db.execute(
                "select * from forecast_result where id not in (select forecast_id from forecast_feedback where forecast_id is not null) order by id desc"
            ).fetchall(),
            drafts=g.db.execute("select * from material_request_item").fetchall(),
        )

    @app.route("/item/<item>/<wh>", methods=["GET", "POST"])
    @app.route("/run/<item>/<wh>", methods=["GET", "POST"])
    def item_page(item, wh):
        row = one("select * from planning where item=? and wh=? and active", item, wh)
        forecast = request.path.startswith("/run")
        if request.method == "POST":
            if forecast:
                rid = run(g.db, row, request.form, app.config["ADAPTER"])
                return redirect(f"/review/{rid}")
            g.db.execute(
                "update item_reorder set level=?,batch=? where item=? and wh=?",
                (
                    number(request.form.get("level")),
                    number(request.form.get("batch")),
                    item,
                    wh,
                ),
            )
            g.db.commit()
            return redirect(request.path + "?saved=1")
        y, status = history(g.db, row)
        return render_template(
            "page.html",
            title="Forecast Run" if forecast else "Item Reorder",
            r=row,
            count=len(y),
            status=status,
            base=fixed(row),
            minimum=settings.MIN_DAYS,
        )

    @app.route("/review/<int:rid>", methods=["GET", "POST"])
    def decision(rid):
        r = one("select * from forecast_result where id=?", rid)
        if request.method == "POST":
            req = review(g.db, rid, request.form)
            if req:
                return redirect(f"/draft/{req}")
            if request.form["action"] == "Regenerate":
                return redirect(f"/run/{r['item']}/{r['wh']}")
            return redirect("/?rejected=1")
        return render_template(
            "page.html",
            title="Review Suggestion",
            r=r,
            done=g.db.execute(
                "select * from forecast_feedback where forecast_id=?", (rid,)
            ).fetchone(),
        )

    @app.route("/draft/<int:rid>")
    def draft(rid):
        return render_template(
            "page.html",
            title="Material Request",
            r=one(
                "select d.*,m.*,f.decision,r.version from material_request d join material_request_item m on m.parent=d.id join forecast_feedback f on f.request_id=d.id left join forecast_result r on r.id=f.forecast_id where d.id=?",
                rid,
            ),
        )

    @app.route("/logs")
    def logs():
        return [
            dict(x)
            for x in g.db.execute(
                "select * from forecast_run_log order by id desc limit 100"
            )
        ]

    return app


if __name__ == "__main__":
    create().run()
