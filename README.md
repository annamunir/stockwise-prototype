# StockWise | CSE325
Local ERPNext simulation for a trusted Windows desktop. Python 3.12 and Edge. Run PowerShell in the project root. Skip venv creation when .venv exists.

```powershell
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py generate.py
& $py -m ai.model
$env:SW_PROVIDER = "local"
& $py app.py
```

Open http://127.0.0.1:5000/ after startup. Select SK01 Main → Item Reorder → Check Forecast → 30 days → Run Forecast → Accept. Try Edit on SK02 North with 47 units. Reject or regenerate SK03. SK25 has only 42 days. Use existing rules without a model from Item Reorder. Accept uses the displayed suggestion. Edit approves the value in the field. One open draft per pair is allowed. No purchases, stock changes or final submission. Ctrl+C stops the app.

SW_PROVIDER defaults to off (fixed rule). local enables an experimental model and mock is for tests. SW_ROLE defaults to manager. Set it to viewer and restart for denial. This emulates a server-assigned role with access to both warehouses, without real login. Never expose Flask publicly. To start fresh, choose an unused file with $env:SW_DB = "demo2.db" before restarting. The CSV is imported only on database creation. Start a new database after regenerating changed data. Startup prunes old records. For a long-running demo run the cleanup command daily from this folder. No scheduled task is installed.

```powershell
& $py -c "from config.settings import DB; from data.store import cleanup,connect; cleanup(connect(DB))"
& $py evaluate.py
& $py -m pytest test_edges.py test_suite.py -s -v --cov=business --cov=app --cov=ai --cov=data --cov-report=term-missing --cov-report=json:evidence/coverage.json
& $py browser_test.py
& $py -m ruff check .
& $py -m ruff format --check .
```

Run evaluation before pytest because TC38/39 read both output files. Tests create isolated SQLite files. Browser tests require installed Edge. Reruns overwrite corresponding evidence. Use only locally trained pickle files. A digest checks corruption, not malicious replacement of both files. Back up evidence before repeating. The first model import can take time.

## Map
- config/settings.py holds environment defaults and policy thresholds.
- ai/model.py fits 3 regressors, ai/adapter.py loads versions and limits waiting.
- business/rules.py validates quantities, business/service.py controls review.
- data/store.py contains SQLite schema, cleanup, joins and ledger checks. issues.csv is generated daily outbound demand in units.
- app.py supplies Flask routes. templates/page.html and static/style.css are the editable design and interactive prototype. design/StockWise.mmd opens in Mermaid. The earlier static prototype URL from Assignment 2 is https://annamunir.github.io/stockwise-prototype/ .
- evidence contains measured outputs. See Submission_Checklist.md for manual evidence limits.
Run & $py benchmark.py for per-method timings. Open design/Prototype.html alongside evidence/ for the offline screenshot walkthrough. The Flask app is the interactive prototype.
Repository: https://github.com/annamunir/stockwise-prototype . The existing index.html is the earlier static prototype. Train locally to create the ignored model and metadata. Final submission files are provided alongside the source.
