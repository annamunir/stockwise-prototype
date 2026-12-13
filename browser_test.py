import json
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from ai.adapter import ForecastAdapter
from app import create
from data.store import connect


def offline(y, h):
    raise ConnectionError()


def main():
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as engine:
        path = Path(folder) / "test.db"
        app = create(path, "local")
        server = make_server("127.0.0.1", 0, app, threaded=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = engine.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 810})
        page.set_default_timeout(10000)
        base = f"http://127.0.0.1:{server.server_port}"

        def snap(name):
            page.screenshot(path=f"evidence/{name}.png")
            print(
                name,
                page.locator("main")
                .inner_text()[:500]
                .encode("ascii", "replace")
                .decode(),
                flush=True,
            )

        def click(text):
            page.get_by_text(text, exact=True).first.click()
            page.wait_for_load_state()

        def forecast(k):
            page.goto(base + f"/run/{k}")
            page.select_option("select", "30")
            click("Run Forecast")

        page.goto(base)
        snap("overview")
        page.locator('a[href="/item/SK01/Main"]').click()
        snap("item")
        click("Check Forecast")
        page.select_option("select", "30")
        snap("run")
        click("Run Forecast")
        snap("review")
        assert "AI-generated" in page.content() and "Confidence score" in page.content()
        click("Accept")
        snap("draft")
        assert "Draft" in page.content()
        forecast("SK02/North")
        page.fill("[name=qty]", "47")
        click("Edit")
        assert "47 units" in page.content()
        forecast("SK03/Main")
        click("Reject")
        assert "No draft created" in page.content()
        forecast("SK03/Main")
        click("Regenerate")
        assert "Forecast Run" in page.title()
        click("Run Forecast")
        assert "/review/" in page.url
        forecast("SK25/Main")
        snap("empty")
        assert "Insufficient history" in page.content()
        app.config["ADAPTER"] = ForecastAdapter(offline)
        forecast("SK01/Main")
        snap("failure")
        assert (
            "AI unavailable" in page.content()
            and "Rule-based fallback" in page.content()
        )
        click("Use existing rules")
        assert "Item Reorder" in page.title()
        browser.close()
        server.shutdown()
        db = connect(path)
        trace = {
            table: [dict(r) for r in db.execute("select * from " + table)]
            for table in [
                "forecast_run_log",
                "forecast_result",
                "forecast_feedback",
                "material_request",
                "material_request_item",
            ]
        }
        Path("evidence/trace.json").write_text(json.dumps(trace, indent=2))
        assert [r["decision"] for r in trace["forecast_feedback"]] == [
            "Accept",
            "Edit",
            "Reject",
            "Regenerate",
        ]
        assert len(trace["material_request"]) == 2
        print("TC-15 TC-35 TC-36 TC-37 PASS")
        db.close()


if __name__ == "__main__":
    main()
