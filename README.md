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

## Assignment 4 reproduction

Use a fresh checkout of a4-final with Python 3.12, pinned dependencies and Microsoft Edge. Run from the repository root in PowerShell. Use the tracked A3 data/issues.csv. The model and version metadata are local generated artifacts. Train once in the fresh checkout. The original A3 instructions above also regenerate data and overwrite historical evidence, so skip those for A4.

```powershell
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py -m ai.model
& $py assignment4_verify.py
& $py assignment4_evaluate.py
& $py assignment4_verify.py
& $py assignment4_regression.py
```

The first verification checks the submitted CSV against the regenerated V1 artifact, stored cases and independent V2 arithmetic. The second checks the rerun. Evaluation replaces evidence/assignment4_cases.json, assignment4_results.csv and assignment4_summary.json. Timings vary. The submitted model SHA-256 is in the summary. Match the pinned Windows environment for binary reproducibility.

The A3 implementation is at a3-final. V0 = 28-day daily mean times horizon. V1 = local. V2 = local_v2 with the bounded trend blend. Seed 425 creates 30 histories. Each version receives the same integer issues before each origin in three runs. Results time the forecasting functions directly. No service fallback or paid API is involved. The review workflow uses the fixed reorder policy when AI is unavailable. SW_PROVIDER defaults to off. For a V2 demo set $env:SW_PROVIDER = "local_v2" and run the app in a fresh database.

The regression runner binds the A3 local entry point separately to V1 and V2 in temporary copies. It writes five assignment4_* text logs under evidence. TC-38/39 check A3 snapshot files. TC-33 only scans the copied source in pytest. The original matrix remains unchanged. The browser tests use installed Edge. A4_PROGRESS.md records the audit, decision, submission checklist and viva notes.
