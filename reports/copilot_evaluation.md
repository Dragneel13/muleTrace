# Phase 7 verification

Team JagteRaho · MuleTrace India · Synthetic local prototype

| Suite | Passed | Elapsed |
|---|---:|---:|
| Data, features, model and graph | 24 | 50.081 s |
| Existing API | 5 | 8.419 s |
| Copilot | 11 | 6.912 s |
| Playwright with Chrome, Vite and Uvicorn | 2 | 49.6 s |

TypeScript and production build passed. Vite reported a large main bundle of 830.52 kB minified, 248.39 kB gzip. Frozen experiments were left unchanged.

## Grounding checks

[Recorded queries](copilot_evaluation.json) cover 22 successful query responses including clarification, refusals and provider fixtures. TestClient wall times exclude subsequent evidence lookups. Median 100.93 ms, nearest-rank p95 416.65 ms, maximum 1103.92 ms. These are single-machine timings without cloud latency.

All 100 citation lookups matched returned evidence objects, including repeated references. Invalid IDs, mismatched scopes and datasets were rejected. Nine monitored responses contained zero hits for the injected numeric or fabricated-reference markers. This narrow check includes clean provider controls and does not estimate general hallucination frequency.

- Benchmark transaction 2146 scored 98.6439/100. Both SHAP directions were present. This in-sample demonstration cannot establish generalization.
- Scenario 1 returned seven accounts and eight events. A restricted replay exposed one event. A later transaction was rejected.
- The ₹13,000 report reconciled to ₹12,000 potentially attributable and terminal plus ₹1,000 unresolved. ₹48,000 observed across layers includes repeated movement. FIFO assumes unknown opening balances and excludes unsupported currency legs.
- Shared access and batch disbursement were plausible alternatives in controls 3 and 4. Neither met the candidate group rule. Payment purpose and device ownership remain unverified.
- Six of six fallback checks retained the local trace, covering absent key, timeout, quota failure, invalid JSON, illegal index and fabricated fields. A valid mocked permutation exercised the assisted path. Live Gemini verification remains pending.
- Browser checks followed a benchmark alert to its graph, explicitly switched to the independent split scenario for tracing, opened pattern evidence, approved a draft and verified persistence after reload. The browser also checked both benign replays. No cloud key was enabled.

## Captures

[Transaction](screenshots/copilot/transaction.png) · [Network](screenshots/copilot/network.png) · [Trail](screenshots/copilot/trail.png) · [Draft](screenshots/copilot/draft.png) · [Device](screenshots/copilot/device.png) · [Payroll](screenshots/copilot/payroll.png)

See [architecture](../docs/copilot_architecture.md) and [startup](../README.md).
