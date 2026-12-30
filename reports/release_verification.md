# Phase 8 · MuleTrace AI local release verification

**Decision — ready for a supervised local synthetic demo. Public deployment remains blocked.** No retraining, threshold changes, cloud calls, uploads or deployments. The [12-file hash inventory](release_hashes.json) matched before and after QA across all nine model directory files and the frozen evaluation, ablation and threshold JSON files.

## Executed checks

| Suite | Passed | Failed in final run | Elapsed |
|---|---:|---:|---:|
| Data, feature, frozen model, graph, tracing | 24 | 0 | 38.992 s |
| Existing FastAPI suite | 5 | 0 | 6.132 s |
| Copilot and scoped search | 15 | 0 | 6.304 s |
| Independent fixtures, recovery and Windows launchers | 5 | 0 | 13.405 s |
| Chrome via Playwright | 3 | 0 | 70.285 s including npm |
| Application and test TypeScript configurations | 2 checks | 0 | 6.755 s together |
| Production build including application type check | 1 build | 0 | 13.390 s |

49 Python tests and three browser tests passed. No skipped tests in the recorded Windows runs. Build checks and HTTP requests are separate from the 52 tests. Vite compiled 2,937 modules in 6.24 s. Main chunk 840.98 kB minified and 251.25 kB gzip, above the 500 kB warning threshold. Python 3.11.9, Node 24.14.0, Vite 7.3.8 and installed Chrome. pip check reported no broken dependencies.

[Live HTTP results](release_live.md) and [JSON](release_live.json) cover 25 successful requests over two Uvicorn lifecycles in 3.213 s with 326.44 MiB combined test client and server peak. Separate Playwright tests killed and relaunched the backend process using the same isolated SQLite path, then retrieved an already issued citation and reloaded saved case data, notes, decisions and an approved draft. The downloaded export was parsed and checked for two attachments, the note and the decision.

[Copilot measurements](release_copilot.json) comprise 29 successful query responses, including refusals and mocked providers, with median 72.80 ms, nearest-rank p95 352.09 ms and max 762.21 ms. These in-process timings exclude citation fetches. All 115 citation lookups matched their response objects. No sentinel hits in nine monitored probes. Six failure fixtures returned genuine local fallback. One valid ordering fixture exercised the optional provider boundary. No live Gemini assessment or general accuracy estimate.

### Findings and fixes during QA

- Three initial copilot assertions failed because Pydantic stripped whitespace after the digest was calculated. Normalizing first fixed the scope checks. Exact transaction searches no longer return partial ID matches when exact mode is selected.
- The original TypeScript project excluded Playwright sources. An expanded check failed on absent Node declarations. Added pinned development types and a second configuration. Both now compile.
- Initial launcher shutdown polling coincided with an h11 closed-connection warning. The launcher now waits for a file acknowledgment after server exit. Repeated launcher checks added no new warning. A missing Python environment was simulated in a temporary directory. A separate file manifest fixture tested missing and restored bundle entries. Mocked missing model readiness returned 503 and recovered to 200. No user assets were removed.
- The browser intentionally requested nonexistent transaction 0 and verified the 404 message. Input errors, empty results, invalid search modes, mismatched datasets, invalid references, rejected tool requests, replay rewind and a forged future cutoff were also exercised.
- An integrity-checked SQLite backup was created before the additive v2 migration. The application database passed integrity checking afterwards. An isolated v1 database retained a seeded note during upgrade. The launcher was tested with browser auto-open suppressed and blocked external proxy settings. A separate Chrome test loaded the production bundle through the launcher, blocked nonlocal browser requests, observed no external origins and obtained the local score.

## Scenario evidence

| Scenario | Checked result |
|---|---|
| Benchmark 2146 | 98.6439/100, in-sample, one transaction citation, positive and negative source-margin shifts |
| Split & merge -1100 | 7 accounts, 8 transfers, clickable pattern and edge tooltip |
| Forward FIFO | INR 13,000 reported, 48,000 observed, 12,000 attributable and terminal, 1,000 unresolved |
| Reported scam | 6 accounts, 5 events, candidate for review |
| Circular activity | 3 accounts, 5 events, circular transfer detected |
| Shared device | 3 accounts, 2 events, zero candidate groups |
| Payroll | 121 accounts, 120 events, zero candidate groups |
| Independent decimal fixture | 30.01 reported, 23.47 attributable, 6.54 unresolved and 26.36 observed. Duplicate IDs, reordered edges, a tied timestamp, currency exclusion and a corrupted terminal total were checked. |
| Independent graph fixture | Four disconnected transfers yielded four weak groups and no candidates |

Account profiling, filtering, pagination, hover, expansion, backward tracing, case operations, approval, persistence and all nine navigation destinations were exercised. Narrow checks targeted 768 px and above. Mobile phones, sustained concurrency, live Gemini, real financial data, cold installation on a new computer and hosted infrastructure were not tested. Local demo identity is shared. Durable citations require the same database, stable artifacts and valid scope. Pre-v2 in-memory references cannot be recovered. Local interpretation is rule-based. No confirmed mule labels exist.

## Reproduce in PowerShell

Use the prepared environment and release artifacts. Tests generate isolated local files. Browser tests use ports 15173, 18123 and 18589. The automated launcher test uses 18588. Keep these free. Run each command from the shown directory.

~~~powershell
.venv\Scripts\python -m pip check
.venv\Scripts\python -m unittest discover -s tests -v
.venv\Scripts\python -m unittest backend.tests.test_api -v
.venv\Scripts\python -m backend.tests.test_copilot
.venv\Scripts\python -m backend.tests.live
Set-Location frontend
npm.cmd run typecheck
npm.cmd run build
npm.cmd test
Set-Location ..
.venv\Scripts\python -m unittest backend.tests.test_release -v
~~~

## Changed paths

- Windows launchers Start MuleTrace.cmd, Stop MuleTrace.cmd and backend/launcher.py.
- backend/app/db/models.py, repositories/ledger.py, schemas/{__init__,copilot}.py, api/v1/{data,copilot}.py and services/copilot/{answer,language,tools}.py under backend/app. Updated configs/copilot_config.json.
- backend/tests/{live,test_copilot,test_release}.py. Temporary live responses have their own directories. Earlier phase reports are preserved.
- frontend/package.json, package-lock.json, tsconfig.tests.json, openapi.json, src/types/schema.ts, src/api/client.ts, src/pages/Monitor.tsx, src/components/{CopilotPanel.tsx,copilot.css}, src/features/{Canvas.tsx,copilot/features.ts}, src/styles/app.css and tests/{servers,workspace.spec,copilot.spec,offline.spec}.ts.
- README.md, docs/{project_architecture,backend_architecture,frontend_architecture,copilot_architecture,api_contracts,deployment_readiness,demo_walkthrough,judge_qa}.md and reports/release_* plus refreshed screenshots. The workspace began with untracked files. This is a manual change inventory. No commit or publication.

See [operator instructions](../README.md), [walkthrough](../docs/demo_walkthrough.md), [judge Q&A](../docs/judge_qa.md) and [staging design and release gates](../docs/deployment_readiness.md).

## Screenshots

| Workspace | 768 × 1024 | 1366 × 768 | 1440 × 900 full page |
|---|---|---|---|
| overview | [PNG](screenshots/768/overview.png) | [PNG](screenshots/1366/overview.png) | [PNG](screenshots/1440/overview.png) |
| india-alerts | [PNG](screenshots/768/india-alerts.png) | [PNG](screenshots/1366/india-alerts.png) | [PNG](screenshots/1440/india-alerts.png) |
| alerts | [PNG](screenshots/768/alerts.png) | [PNG](screenshots/1366/alerts.png) | [PNG](screenshots/1440/alerts.png) |
| accounts | [PNG](screenshots/768/accounts.png) | [PNG](screenshots/1366/accounts.png) | [PNG](screenshots/1440/accounts.png) |
| network | [PNG](screenshots/768/network.png) | [PNG](screenshots/1366/network.png) | [PNG](screenshots/1440/network.png) |
| trails | [PNG](screenshots/768/trails.png) | [PNG](screenshots/1366/trails.png) | [PNG](screenshots/1440/trails.png) |
| cases | [PNG](screenshots/768/cases.png) | [PNG](screenshots/1366/cases.png) | [PNG](screenshots/1440/cases.png) |
| demo | [PNG](screenshots/768/demo.png) | [PNG](screenshots/1366/demo.png) | [PNG](screenshots/1440/demo.png) |
| payroll | [PNG](screenshots/768/payroll.png) | [PNG](screenshots/1366/payroll.png) | [PNG](screenshots/1440/payroll.png) |
| evaluation | [PNG](screenshots/768/evaluation.png) | [PNG](screenshots/1366/evaluation.png) | [PNG](screenshots/1440/evaluation.png) |
| data | [PNG](screenshots/768/data.png) | [PNG](screenshots/1366/data.png) | [PNG](screenshots/1440/data.png) |

[transaction](screenshots/copilot/transaction.png) · [network](screenshots/copilot/network.png) · [trail](screenshots/copilot/trail.png) · [draft](screenshots/copilot/draft.png) · [device](screenshots/copilot/device.png) · [payroll](screenshots/copilot/payroll.png) · [compact](screenshots/copilot/compact.png) · [offline](screenshots/copilot/offline.png)
