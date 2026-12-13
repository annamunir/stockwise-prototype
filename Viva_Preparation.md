# StockWise viva preparation

## Two-minute live demo
1. Use the README commands and a fresh SW_DB file. Enable local. Wait for Flask to start.
2. Filter SK01, choose Main, open Item Reorder and select Check Forecast, 30 days. Describe 540 usable days. The recorded point was 114.19. Safety is 8 and projected is 12. Ceiling gives 111.
3. Accept. Show MR-1 is Draft and open Run log. No submit endpoint exists. Try accepting another suggestion on this pair to show duplicate prevention.
4. On SK02 edit to 47. Reject SK03 and show no new draft. SK25 demonstrates fixed recovery. Set SW_PROVIDER to off and restart to demonstrate the ordinary rule.
5. Run `.\.venv\Scripts\python.exe -m pytest test_edges.py -v`. Explain the original red tests and the green retest.

## Questions to practise
- **Why boosting?** Each tree corrects earlier residuals. The pooled model learns nonlinear relationships among lags, recent change and calendar values. One model predicts each horizon total. It can miss levels beyond the training range.
- **What prevents leakage?** Features end before the target. Every training and calibration label ends within its own split. A later test forecast can use earlier observed test days. Windows overlap, so results are correlated.
- **How is uncertainty shown?** The validation 80th percentile of scaled absolute residuals is multiplied by the square root of predicted units plus one. Coverage was 75.64%, with rare cases only 55.86%. The 0.60 score gate uses relative width. It is an unvalidated heuristic.
- **Why no release?** MASE fell 11.7% but fixed had 70 short days against 179 for Boost. Fixed held more inventory. The simulation assumes immediate approval, no variable delays and no cost model.
- **Can we swap the model?** Supply a callable taking daily units and horizon to ForecastAdapter. Preserve the result fields. Show TC-10 and retest invalid and slow outputs. Only the service gets database access.
- **What made the old code unsafe?** Python compares True as 1. A negative-only guard would not stop it. Exact type checks now reject Boolean values. An old fixed decision could also survive a settings change. check_current recomputes the fixed suggestion while holding a write lock.
- **What if a model hangs?** The caller stops waiting after two seconds. A running thread may continue. Isolate production inference in a process and monitor capacity.
- **How real is the ERP?** Local SQLite simulates 11 entities. A server role stands in for authentication. No external provider, live ledger, mobile validation, purchase submission or seven-day uptime claim.
- **What would change with a 120-day minimum?** Update config/settings.py, retrain, test 119/120, refresh model metadata and rerun the experiment.

## Individual technical defense

**Anna Munir (55%)** worked on the model, dataset, evaluation, documentation and coordination. Walk through generate.py, ai/model.py and evaluate.py. Use SK04 to explain how a sudden spike can outweigh average accuracy gains. Show why SK25 receives no AI estimate.

**Ashir Rehan Khan (45%)** worked on backend integration, UI, testing and failure handling. Walk through app.py, templates/page.html and business/service.py. Demonstrate Edit with 47 units, then show the stale-rule regression and timeout fallback.

The percentages are team-reported responsibilities. No timesheets or separate student commits are implied.
