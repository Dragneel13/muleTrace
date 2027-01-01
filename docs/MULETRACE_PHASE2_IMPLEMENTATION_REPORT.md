# MuleTrace AI · Phase 2 implementation and verification

## Scope and baseline

Only the three intelligence features were implemented. Development stayed on main at 2e63ba35f81a41ea8b5a03841aa75a3f81932779 with the existing uncommitted guest, deployment and Phase 1 work. The full starting inventory is in `.cloud-state/p2/status.txt`. All 21 files in the approved Phase 1 local checkpoint matched the checkout byte for byte. The pre-edit archive `.cloud-state/p2/before.zip` passed integrity checks for 241 tracked and nonignored files. The existing offline distribution and guest-v2 were left in place. No public operation, new dependency, migration, training, provider call or credential change was required.

The Phase 1 report records 69 passing executions and two resolved development issues (hot reload and a cached request). The approved baseline was checked against the guest builder, existing routes, release logs and sources. This run repeated the regression suites with the changes. It did not perform a separate full deployment or live benchmark rerun. Installed FastAPI 0.115.12, Pydantic 2.11.5, DuckDB 1.4.3 and XGBoost 3.0.4 are unchanged. The browser uses the existing React/Vite, query cache and HashRouter. All new panels are embedded in existing workspaces.

## Acceptance ledger

|ID and starting gap|Status|Changed or reused symbol|Test and expectation|Observed result and residual risk|
|---|---|---|---|---|
|P2.1 · Raw source-specific payloads|VERIFIED|backend/app/schemas/intelligence.py Scope, Bundle, Impact; frontend/src/components/Intelligence.tsx|test_comparison_api, test_frozen_points, test_as_of_and_conflicts. Check scope, date, input and service errors.|422 for invalid configuration, 404 for absent or out-of-window records, 503 for operating-point read failure. Data revision uses the existing file timestamp, so restoring a copy can invalidate a source conservatively.|
|P2.2 · No synthetic account comparator|VERIFIED|configs/references.json; services/review.py compare_profile and reference_for; pages/Monitor.tsx Accounts|test_comparison_api and payroll browser workflow. Require manual choice and explicit unknown signals.|Six profiles. SIM-0 had 120 transfers over 238 seconds, no prior observations, matching timing and unknown recurrence. Missing device was unknown. D31 had a simulated shared link. No verified business classifications.|
|P2.3 · No independent period fixtures|VERIFIED|backend/tests/test_intelligence.py ComparisonTests|test_repeat_and_counterexample, test_collections_and_mixed, test_sparse_and_device. Change recipients, add future event, rename IDs.|2 of 3 current peers repeated. Replacing peers produced 0 of 3 and changed the explanation. Future additions and renaming left results unchanged. Constant receipts contradicted variability despite repeated collection dates. Historical support is limited by coverage.|
|P2.4 · Inconsistent evidence across modules|VERIFIED|services/copilot/evidence.py assertions and merge; api/v1/workflow.py evidence|test_trace_and_dedup, test_as_of_and_conflicts. Require one stable transfer assertion, opposite assessments retained and conserved money.|Same transfer ID across transaction, graph and trail. INR 13,000 reported, 12,000 attributable and terminal, 1,000 unresolved. Gross movement 48,000. Two opposite decisions retained. Unknown reason is a gap, never a fabricated edge.|
|P2.5 · Existing raw snapshots and scoped citations|VERIFIED|workflow.snapshot and attach, services/copilot/answer.py respond, api/v1/copilot.py evidence, shared.tsx Save|test_snapshots_and_citations, test_missing_shap, guest.spec.ts, copilot.spec.ts. Retry, append, export, reject cross-guest and stale access.|Retry kept one snapshot. A different profile appended a second with the first unchanged. Wrong guest and dataset denied. Stale citation returned 409. Missing model artifact left source records available. A genuinely incomplete deployment still fails the existing readiness gate.|
|P2.6 · Existing static evaluation|VERIFIED|api/v1/data.py impact; pages/Validate.tsx Evaluation and Intelligence.tsx Simulator|test_frozen_points and browser capacity change. Check test supports, score direction and frozen policy.|One cutoff each, same 1,384,809 held-out rows, same 1,641 positives. Two false positives and eight misses for CTGI versus seven and four for BGT. No continuous threshold control.|
|P2.7 · No operational projection|VERIFIED|services/review.py project and schemas/intelligence.py Assumptions|ImpactTests.test_challenge and test_boundaries. Check challenge, zero, undefined, fractional inputs and identical counts.|300 alerts, 100 false alerts, 50 misses, 240 capacity, 60 excess, 50 hours, INR 30,000 full and INR 24,000 limited. Zero analysts gave zero limited spend and all alerts excess. Zero volume kept recall 0.8. Undefined ratios and empty N handled.|
|P2.8 · No combined delivery journey|VERIFIED|cloud/guest/phase2.spec.ts, pages/Explore.tsx Replay, Cases.tsx and Trails.tsx|Complete payroll, switch reference, save mixed evidence, reload, ask local summary, follow transaction, change capacity and reset. Also compare network and trace IDs and export.|Both new Chrome journeys passed. Unavailable device and model evidence, invalid minutes and a simulated artifact failure were visible. Case context survived. Transfer −1100 had the same ID and limitations in network, trail and export. No hosted verification.|

## Reference design

GET /api/v1/references supplies the manual selector. Version synthetic-v1 uses editable demonstration assumptions in configs/references.json. These are reference hypotheses, never measured customer behaviour. No suggested default or legitimacy percentage. Comparisons are read-only. A contradiction identifies something to investigate. A match suggests alternative context and has no effect on scores, review decisions or case status. Overlap text names alternatives for manual comparison.

- The end is one second beyond the latest observed ledger timestamp at or before the selected cutoff. Two adjacent 30-day source-clock windows are clipped by the selected start. All intervals are half-open. A calendar span with no recorded activity gives insufficient evidence. The comparison excludes self-transfers, future events and labels. The account graph is separately bounded. Its default payroll view can show 99 local edges while the ledger comparison reads all 120. The account page's existing 7-day and 28-day windows remain separately labelled.
- Up to 2,000 recent focal transfers are retrieved, with one extra row to detect truncation. When truncated, match conclusions become unknown. A minimum of three directional events is needed in a period. Recurrence divides the size of the intersection by distinct current peers. Under 50% contradicts the repeat assumption. Amounts are separate by currency. Range divided by median requires a nonzero median. Unknown covers missing, insufficient and deliberately descriptive signals.
- Payroll looks for outbound batches within 3,600 seconds, at least 75% distinct peers, repeated recipients and batches starting 30 ± 7 days apart. New recipients or dispersed timing challenge this account of activity. One batch leaves recurrence unknown.
- Merchant collections look for inbound receipts on multiple dates, diverse payers and amount spread of at least 25% of the median. Single-date or uniform collections can contradict these assumptions. Registration and invoices are external.
- College fees use two receipt periods with clusters and a common fee value in the same currency. No common value contradicts that assumption. Enrolment and schedules are unavailable.
- NGO donations use diverse payers and variable amounts. These overlap with collections. Donor documentation and business context are needed.
- Small businesses use outgoing continuity, multiple payment dates and returning suppliers. One-off suppliers can contradict recurrence. No entity registration is inferred.
- Device comparison requires synthetic sender links within the observed period. A second distinct sender on a common device supports co-use only. Missing links are unknown. No family or coordination inference. No verified device source was introduced.

## Evidence and persistence

The existing source readers, transactional case writes, ownership checks, export and Copilot retrieval remain authoritative. GET /api/v1/evidence takes dataset, kind, ref and optional start, end and account profile. Each assertion includes dataset revision, stable ID, subject, typed source/ref, category, factual text, units where relevant, observed time if known, method, limitations and verification status. The UI resolves source/ref through existing routes without dropping the active case. Categories separate supporting observations, mitigating context, missing facts and verification work. Observations, derived results, model interpretations, assessments and recommendations are distinguished in detail.

The stable key hashes dataset, revision, canonical source, reference, category, basis, text, method, units and observed time. Alert and transaction views canonicalize to transaction. A changed assertion or opposite assessment is distinct. The case view merges duplicate items, preserving original snapshot bodies. Chronological transaction examples are limited to six, local motifs to five and model contributions to two per sign. Model shifts only describe the model. The snapshot records the user input, strict FIFO attribution, unresolved arithmetic, uncertainty around mixed funds and balances, and recommendations to verify independent records. Source references cannot prove recovery, ownership or intent.

POST /cases and POST /cases/{id}/entities accept account profile and date bounds. The normal write transaction appends versioned assertions, sequence and a fingerprint alongside the original evidence. Identical attachments are idempotent. Earlier cases can retain raw-only snapshots. GET /cases/{id}/export preserves references, limitations and original data. The Copilot still uses its scoped, actor-bound citations and bounded context. A stable assertion ID can appear inside a separately scoped clickable citation. Legacy records without that revision cannot provide the same freshness guarantee. No notes or raw records are sent to a provider. Cloud assistance still requires explicit existing controls and was disabled during verification.

### Example API excerpts

All paths below are relative to /api/v1. These are selected fields from synthetic requests. A guest needs the existing session cookie and CSRF protection for writes.

```text
GET /evidence?dataset=case4&kind=account&ref=SIM-0&profile=payroll
{"version":"evidence-v1","dataset":"case4","kind":"account","ref":"SIM-0",
 "comparison":{"version":"synthetic-v1","counts":[0,120],"coverage":"Insufficient comparable periods"}}

POST /cases
{"dataset":"case4","title":"Timing review","kind":"account","ref":"SIM-0","profile":"payroll","reason":"Verify recurrence independently"}

GET /evaluation/impact?volume=10000&analysts=5&hours=8&minutes=10&cost=100
{"version":"impact-v1","artifact":"ctgi-v1","comparable":true,
 "points":[{"model":"BGT","tp":1637,"fp":7,"fn":4,"tn":1383161,"capacity":240},
           {"model":"CTGI","tp":1633,"fp":2,"fn":8,"tn":1383166,"capacity":240}]}
```

## Held-out simulator

src/models/evaluate.py uses the positive class is_laundering and compares the higher-is-riskier raw model output with the high threshold using ≥. The simulator only consumes the saved test matrices in reports/model_evaluation.json. It checks reports/threshold_analysis.json against artifacts/models/frozen.json. The serving subset and graph fixtures never enter evaluation. SHA-256 prefixes matched the local guest package for evaluation (08bf715ec4ab7abb), both policy files (ea2824bd239432b3) and CTGI.ubj (17f6b40eeeaf1d10). No per-row predictions were reconstructed.

|Model|Frozen cutoff|TN|FP|FN|TP|Precision|Recall|
|---|---:|---:|---:|---:|---:|---:|---:|
|Behavioural + graph + temporal|0.8857393264770508|1,383,161|7|4|1,637|99.5742%|99.7562%|
|Full CTGI|0.947188138961792|1,383,166|2|8|1,633|99.8777%|99.5125%|

Precision is TP/(TP+FP), recall TP/(TP+FN). Empty denominators are unavailable. Zero N omits the point. Missing or unequal row or positive counts trigger a comparison warning. Common split provenance comes from the evaluation pipeline, since aggregate counts alone cannot establish row identity. No interpolation. At their respective cutoffs CTGI has fewer false alarms among its flagged rows while missing four more positives. This does not establish causality or operational performance in banking.

For daily volume V, analysts A, hours H, minutes M and INR per review C, daily alerts = V(TP+FP)/N, false alerts = V·FP/N and missed positives = V·FN/N. Review slots = floor(A·H·60/M). Excess = max(0, alerts − slots). Workload hours = alerts·M/60. Full cost = alerts·C. Capacity-limited cost = min(alerts, slots)·C. Fraction arithmetic keeps precision through calculation. The UI formats estimates. Inputs are finite and nonnegative, with V ≤ 10¹², whole A ≤ 10⁷, H ≤ 24, M from 0.001 to 1,440 and C ≤ 10⁹. Capacity is illustrative, uses one review per alert and assumes the benchmark prevalence and error rates carry over. Excess describes a single day. There is no backlog, case conversion or staffing effectiveness model. The 1,000-row challenge is confined to tests.

## Commands and verification

Run from the project root in PowerShell unless specified. Logs are in `.cloud-state/p2`. The local-only suites used temporary databases. A preliminary stdin TestClient probe stalled and was interrupted without a result. The same routes were subsequently exercised through unittest and the guest browser. This probe is excluded. Intermediate backend runs passed 32 and then 42 tests. The first development guest run passed 6 and the offline run passed 3. Only the final matrix below counts.

|Final check|Command or working directory|Exit|Result|Log|
|---|---|---:|---|---|
|Data, graph and frozen model regression|.venv/Scripts/python -m unittest discover -s tests|0|24 passed in 77.994s|core.log|
|Backend plus 11 independent tests|.venv/Scripts/python -m unittest discover -s backend/tests -v|0|43 passed in 54.221s|backend-final.log|
|Guest expiry, access, quota, reset and limits|.venv/Scripts/python -B cloud/guest/check.py .cloud-state/guest-p2final/api -v|0|5 passed in 1.054s|final/check.log|
|TypeScript application and tests|frontend · npm.cmd run typecheck|0|Passed|types.log|
|Local production build|frontend · npm.cmd run build -- --outDir ../.cloud-state/p2/offline-dist|0|Vite 10.19s|build-final.log|
|Offline Playwright|frontend · npm.cmd test|0|3 passed in 1.8 minutes|offline-final.log|
|Guest Docker build|docker build -t muletrace:p2final .cloud-state/guest-p2final/api|0|Verified 24 synthetic files, 13,284,028 bytes|final/docker.log|
|Guest production build|.cloud-state/p2/final/browser · npm.cmd run build|0|Vite 18.66s|final/build.log|
|Guest Chrome over local HTTPS|.cloud-state/p2/final/browser · node node_modules/playwright/cli.js test|0|7 passed in 3.3 minutes|final/guest.log|

The final total is 82 test executions across suites, comprising the previous 69 plus 11 independent backend tests and two new browser journeys. Browser runs deliberately repeat workflows in different configurations. Type checks and builds are additional checks. The three offline checks cover local Copilot, the preserved offline production bundle and the nine-workspace journey against updated source. The expected invalid ID 0 returned 404. The only interrupted probe above is outside the test totals.

Guest reproduction uses the existing sanitized .cloud-state/phase9b source. Use unused output paths. The builder refuses to overwrite an existing package. The test used a local node_modules junction to the previously installed, lockfile-backed Phase 1 browser dependencies. A fresh offline install is shown for an independent prepared checkout with npm cache and Docker base layers available.

```powershell
$env:LIVE_GUEST=''
$env:COPILOT_PROVIDER='local'
$env:GEMINI_API_KEY=''
.venv/Scripts/python cloud/guest/build.py p2final
New-Item -ItemType Directory .cloud-state/p2/final
Copy-Item .cloud-state/guest-p2final/ui .cloud-state/p2/final/browser -Recurse
.venv/Scripts/python cloud/guest/prepare_tests.py p2final
docker build -t muletrace:p2final .cloud-state/guest-p2final/api
.venv/Scripts/python -B cloud/guest/check.py .cloud-state/guest-p2final/api -v
Set-Location .cloud-state/p2/final/browser
npm.cmd ci --offline --no-audit --no-fund
npm.cmd run build
node node_modules/playwright/cli.js test
```

Final local guest runs used 512 MiB memory, the same memory-plus-swap limit and 0.5 CPU. Launch or restart to readiness ranged from 7.707 to 10.739 seconds. Largest sampled server high-water mark was 183,276 KiB (179.0 MiB). The maximum observed container memory.peak was 127,524,864 bytes, a different accounting measure. No OOM kills. These serial tests confirm the workflow fits the local limits. They do not predict public concurrency, cold-start billing or uptime. The existing Vite chunk warning remains (guest entry 860.99 kB, 258.38 kB gzip). All final tests passed without skips. Local integrity checks found 22 changed or added files, matching packaged application sources, unchanged original distribution and guest-v2 files (123 checked), and no matching common key patterns in the changed files. git diff --check exited 0. The final guest suite captured 48 PNGs.

The guest screenshot directory is `.cloud-state/p2/final/guest-shots/`. Use comparison.png, evidence.png, summary.png, impact.png and trace-evidence.png alongside the 768, 1366 and 1440 workspace captures. The simulated 503 on the final capacity change is a deliberate Playwright error-path interception. Real held-out results supply the normal workflow. The missing-model check temporarily changes the model path in an isolated Python test. No artifact was removed.

## Local demonstration and handoff

1. Demo Replay → Payroll → Advance to final event → Compare sender activity. Select Shared device for missing metadata, then Payroll for the observed batch. Expand reasons and evidence. Do not claim confirmed payroll or mule status.
2. Save to case with an evidence reason. Reload, expand Evidence and uncertainty, use Copilot → Summarize this investigation and open a cited transaction. Inspect unavailable TreeSHAP on a graph-only fixture. For live model explanations use benchmark transaction 2146. For a trace use the existing split-and-merge INR 13,000 guided example.
3. Open Model Evaluation → Investigation impact simulator. Set analysts to zero, check excess, reset and return to the case. External ownership, business records, source-of-funds verification, real prevalence, costs and case conversion require additional evidence.

Changed paths relative to the project root

- backend/app/schemas/{__init__,intelligence}.py, services/review.py, services/copilot/{answer,evidence}.py and api/v1/{data,workflow,copilot}.py. The service and API paths are under backend/app.
- configs/references.json and backend/tests/test_intelligence.py.
- frontend/src/components/{shared,Intelligence}.tsx and frontend/src/pages/{Monitor,Explore,Trails,Cases,Validate}.tsx.
- cloud/guest/{build.py,prepare_tests.py,guest.spec.ts,phase2.spec.ts} and docs/MULETRACE_PHASE2_IMPLEMENTATION_REPORT.md.

The local changed-file checkpoint is `.cloud-state/p2/phase2-local.zip`. Keep the archives local. To reverse, extract before.zip separately, compare these paths and selectively restore prior versions, preserving any intervening work. Set aside the added intelligence schemas, evidence adapter, test files, configuration, React component and report if reversing. No database rollback is needed. Older code will ignore additional snapshot fields. The future guest build must include the references JSON, Python modules and frontend additions. No upload or hosted operation occurred.

**Recommendation** · Ready for Phase 2 review. No local release blocker identified. Keep deployment and Phase 3 on hold pending separate approval.