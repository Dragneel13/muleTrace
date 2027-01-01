# MuleTrace 2.0 final audit and handoff

## Decision

Online demo readiness is CONDITIONAL pending an approved staging verification. Production readiness is HOLD. The local synthetic application passed the recorded regression suites. The public URL and current hosting billing were not tested. No deployment was made.

The checkout starts at 2e63ba35f81a41ea8b5a03841aa75a3f81932779 on main with substantial uncommitted work. The starting tree is preserved in .cloud-state/p4/start.zip. The release checkpoint preserves the working source changes. The synthetic data and frozen models remain in the local environment.

The strongest verified capabilities are the guided investigation with exported evidence, chronological graph and principal reconstruction, and reproducible frozen transaction scoring. The main limits are missing confirmed account labels, incomplete cloud graph coverage and unverified live hosting.

## Coverage

|Workspace|Function|Local evidence|
|---|---|---|
|Overview|Counts and guided entry|workspace.spec.ts and phase3.spec.ts|
|Risk Alerts|Filters and transaction details|phase1.spec.ts and workspace.spec.ts|
|Network Explorer|Bounded graph and patterns|phase2.spec.ts and workspace.spec.ts|
|Money Trails|FIFO allocation and uncertainty|test_audit_phase4.py and phase2.spec.ts|
|Accounts|History and synthetic comparison|phase2.spec.ts and test_intelligence.py|
|Cases|Notes, decisions and export|guest.spec.ts and workspace.spec.ts|
|Demo Replay|Cutoffs and scenarios|phase1.spec.ts and phase3.spec.ts|
|Model Evaluation|Frozen metrics and staffing projections|phase2.spec.ts and audit_frozen.py|
|Data Management|Dataset coverage|workspace.spec.ts|

The three added intelligence areas are scoped evidence, comparison with synthetic reference profiles and the impact simulator. Copilot uses the evidence service and local responses. Candidate patterns and model scores are leads for review. Confirmed mule status is unavailable.

## Architecture and methodology

The React and Vite client calls FastAPI. DuckDB queries synthetic Parquet, SQLite holds scoped cases and evidence, and the guest build supplies a bounded dataset. Frozen XGBoost models predict transaction Is_laundering. CTGI combines behavioural, graph, temporal and context features. Historical predictors exclude outcome labels and raw identifiers. The chronological train, validation and test partitions contain 6,690,227, 1,429,816 and 1,384,809 transactions. The independent read-only inference script reproduced all seven test confusion matrices and precision, recall and F1 to 1e-10. CTGI has 1,633 TP, 2 FP, 8 FN and 1,383,166 TN. BGT has 1,637 TP, 7 FP and 4 FN. Context increased precision and reduced recall on this test. Ranking curves were not independently regenerated.

The split and merge example contains eight transfers across seven accounts. Gross movement is ₹48,000. Of ₹13,000 reported, ₹12,000 is attributable under FIFO and ₹1,000 remains unresolved. Coverage is 92.31%. Principal is counted once. Opening balances and competing funds are unknown. The independent staffing fixture gives 300 alerts, 100 false alerts, 50 misses, 50 hours, 240 capacity, 60 excess, ₹30,000 demand cost and ₹24,000 completed cost. These are illustrative projections.

## Bridge from Phase 9B

|Area|Phase 9B foundation|MuleTrace 2.0 changes|
|---|---|---|
|Access|Guest cookie, CSRF, isolated SQLite|Reuses guest access and scoped evidence|
|Investigation|Graph, replay and money trails|Adds connected evidence and comparison explanations|
|Review|Cases and export|Adds grouped review and snapshot context|
|Copilot|Scoped local answers|Reuses evidence assertions and citations|
|Validation|Frozen evaluation and dataset catalogue|Adds interactive workload projections|
|Interface|Nine workspaces and existing theme|Adds guided complaint path, responsive controls and split bundles|

## Verification

The original 93 executions passed locally across core, backend, guest security and browser suites. Four additional independent financial tests passed. The original browser suites used local Chrome and the sanitized Docker backend. Both production builds and TypeScript checks passed. The local guest image ran under a 512 MiB limit and half a CPU. Startup to readiness ranged from 7.214 to 12.843 seconds in the recorded browser runs. Process high water and cgroup memory samples are in .cloud-state/p4/guest.log. No live load test was performed.

The initial independent test harness selected an unrelated database fixture and failed. It was corrected to select the synthetic scenario. The performance probe measured responses but encountered a Windows temporary SQLite cleanup error. The recorded timings are usable as local observations. Initial dashboard 376 ms, warm median 18 ms. Accounts one row 193 ms and 161 ms. Transaction 2146 detail 360 ms and 322 ms. Each used five warm requests through an in-process test client.

## Evidence and limitations

Guest isolation, expiry, reset and export authorization passed local checks. Browser tests cover keyboard navigation, zoom and representative failures. Full screen reader testing and exhaustive partial response testing remain open. Cloud subset coverage is incomplete. Synthetic references do not establish legitimate identity. No verified KYC or confirmed mule labels exist. High synthetic test metrics cannot establish banking performance.

## Defensible claims

|Claim|Evidence|Avoid|
|---|---|---|
|Explainable transaction scoring|ML_VALIDATION_REPORT.md|Confirmed criminal identification|
|Bounded money reconstruction|test_audit_phase4.py|Recovered funds|
|Evidence grounded review|SECURITY_AUDIT.md and browser tests|Autonomous adjudication|
|Illustrative capacity planning|project in review.py|Actual bank savings|

## Three minute demonstration

0–30 seconds start the guided complaint. 30–70 inspect the network. 70–110 trace the money. 110–150 review Copilot citations. 150–180 save and export. This is a suggested narration schedule. Use Demo Replay or the Windows offline launcher if the guide is unavailable.

## Next five actions

1. Verify the approved release on an isolated hosted staging environment before any public switch.
2. Confirm current hosting allowance, volume persistence and backup recovery.
3. Complete screen reader and extended partial response checks.
4. Reconcile source coverage and collect independently validated account context before real use.
5. Establish production monitoring, retention, security review and model governance.

## Supporting documents

[Product audit](FINAL_PRODUCT_AUDIT.md) · [Architecture](TECHNICAL_ARCHITECTURE.md) · [Security](SECURITY_AUDIT.md) · [ML validation](ML_VALIDATION_REPORT.md) · [End to end tests](END_TO_END_TEST_REPORT.md) · [Deployment](DEPLOYMENT_READINESS.md) · [Demo guide](HACKATHON_DEMO_GUIDE.md) · [Limitations](KNOWN_LIMITATIONS.md)

The local checkpoint is .cloud-state/p4/release.zip. Preserve the original checkout and use the documented backup and rollback procedure for any future approved release.
