# A4 AI evidence

## OpenAI Codex task prompt

```text
Urgently finalize Assignment 4 of StockWise. My teammate Ashir has now provided his completed implementation in StockWise_Assignment4_Project.zip and his report in Assignment 04.docx.

GitHub is already connected to https://github.com/annamunir/stockwise-prototype.

Do not rebuild Assignment 4 from scratch.

PHASE 1 — SAFE MERGE
- Extract the supplied ZIP into a temporary folder.
- Compare it with the existing A3 workspace and remote repository.
- Safely merge genuine A4 changes while preserving .git, .venv, A3 documents, original UI colours and commit history.
- Do not commit duplicate project folders or input ZIPs.
- Identify the genuine submitted A3 commit for the a3-final tag.

PHASE 2 — AUDIT AND CORRECTIONS
Read SCD-Assignment-04.pdf, Assignments 1–3, Ashir's Assignment 04.docx and supplied implementation. Verify every rubric requirement and correct only actual issues.

Previously identified concerns:
- Incorrect requirement/test ID mappings.
- Reconcile 38 automated tests with the 39-case A3 test matrix and blocked TC-33.
- Verify V1 matches the original A3 model, including features, horizons, units and training artifacts.
- V2's stated 2% difference between recent and prior means appears inconsistent with its normalized daily slope calculation. Inspect and correct if necessary.
- Distinguish the 28-day forecasting baseline from the fixed reorder inventory policy.
- Verify all 30 evaluation cases, three repeated AI runs, acceptance criteria, MAE, pass rates, timings, cost measures and comparison tables.
- Verify TC-40–44 and their actual outputs.
- Check cause analysis, adoption decisions and consistency with A1–A3.
- Do not retrospectively claim acceptance criteria were established before testing unless supported by evidence.

PHASE 3 — TESTING
- Reuse Ashir's implementation and evaluation scripts.
- Run the full regression suite and A4 tests.
- Reproduce the evaluation and verify supplied CSV/JSON results.
- If code changes, regenerate affected evidence and report values.
- Preserve negative AI results if genuine. Never fabricate or manipulate results.

PHASE 4 — FINAL REPORT
- Correct Ashir's existing report rather than unnecessarily rewriting everything.
- Complete all Q1–Q4 requirements and appendices.
- Match A3's cover page, university logo, Times New Roman, black-and-white headings, simple uncoloured tables, headers and footers.
- Follow Sir's exact A4 formatting instructions.
- Preserve original colours in application screenshots and prototypes.
- Verify student details and contributions. Do not invent a group number.
- Retain accurate Copilot disclosures and add actual Codex assistance disclosures. Do not fabricate missing Copilot logs, tool versions, prompts or raw outputs.
- Generate final Assignment_04_StockWise.docx.

PHASE 5 — GITHUB AND SUBMISSION
- Update README with reproduction instructions.
- Include required scripts, test data, results CSV, summary JSON, regression logs and genuine AI evidence.
- Create a3-final at the genuine submitted A3 commit and a4-final at the completed A4 commit.
- Commit and push the verified A4 files and both tags.
- Never force-push or overwrite A3 history.
- Verify remote files and tags.
- Provide final submission checklist and brief viva notes.

Time is extremely limited. Reuse existing work, avoid unnecessary changes, minimize token usage and execute rather than just planning. Save progress in A4_PROGRESS.md. At completion, report actual results, corrections, final file paths, GitHub status and only genuine outstanding blockers.
```

Codex audited the supplied work, implemented corrections, tested the software, revised the report and prepared Git evidence. The actual changes are in the tagged files and logs. No complete session export is attached.

## GitHub Copilot via Copilot SDK in VS Code

Ashir's report attributes the V2 change and initial report script to Copilot. Version, original session export and report script prompt unavailable. Retained prompt, raw excerpt and supplied implementation follow in that order.


```
Add a bounded recent-trend correction to the existing local Gradient Boosting prediction. Keep the original V1 prediction as the base, activate only when the 14-day mean differs from the prior 14-day mean by at least 2%, cap the trend weight at 25%, and keep the result non-negative.
```

```
def trend_adjusted_prediction(y, h, model):
    boost = max(0.0, float(model.predict([features(y)])[0]))
    recent_mean = float(np.mean(y[-14:]))
    prior_mean = float(np.mean(y[-28:-14]))
    slope = (recent_mean - prior_mean) / 14.0
    relative_change = abs(slope) / max(recent_mean, 1.0)
    if relative_change < 0.02:
        return boost
    trend_daily = recent_mean + 0.5 * h * slope
    trend_total = max(0.0, float(h * trend_daily))
    weight = min(0.25, relative_change)
    return max(0.0, float((1.0 - weight) * boost + weight * trend_total))
```

```
def trend_adjusted_prediction(y, h, model):
    """V2: add a bounded short-term trend correction to the V1 Boost result."""
    boost = max(0.0, float(model.predict([features(y)])[0]))
    recent_mean = float(np.mean(y[-14:]))
    prior_mean = float(np.mean(y[-28:-14]))
    slope = (recent_mean - prior_mean) / 14.0
    relative_change = abs(slope) / max(recent_mean, 1.0)
    if relative_change < 0.02:
        return boost
    trend_daily = recent_mean + 0.5 * h * slope
    trend_total = max(0.0, float(h * trend_daily))
    weight = min(0.25, relative_change)
    return max(0.0, float((1.0 - weight) * boost + weight * trend_total))
```
