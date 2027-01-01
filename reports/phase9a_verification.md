# Phase 9A verification and handover

**Local release candidate verified. Deployment awaits approval.** The [operator guide](../docs/phase9a_operations.md) contains the provider comparison, cost assumptions, account requirements, environment settings, exact staging and upload commands, rollback procedure and checks still required on a host. No infrastructure purchased, public deployment executed, credentials uploaded, model fitting performed or Git push made in this continuation.

## Recovery audit

The incoming tree was clean on main at 2e63ba3, following 3dffc05 (Phase 9A) and f2861fb. The prior report called preparation complete but explicitly left browser and Docker testing outstanding. Existing work included the subset generator, SHA manifest, cloud middleware, session-specific SQL and evidence scoping, frontend gate, CSRF, rate limits, SQLite backup utility, Dockerfile and provider templates. File history establishes the incoming work, not the identity of the tool that wrote each line. The repository changed during handoff. An earlier local subset attempt treated sparse sessions as an alignment failure. The committed implementation already handled sparse sessions and was retained.

The ignored backup at `.cloud-state/pre9a-1798624944700025700/` includes a verified all-refs Git bundle, models, frontend build, cloud data and a SQLite online backup with a successful integrity check. It is on the same machine. The full offline data directory was left in place. Before further edits the existing local API returned 9,504,852 transactions and 10,351 alerts. Five release tests and the offline browser smoke passed.

**Prior exposure needs owner review.** Read-only checks confirmed the GitHub origin and deploy-cloud-free branch. Commit 9a7b7ed included synthetic data and an application SQLite file. 41ec9c3 removed the database from the branch tip. History still includes it. In-memory inspection found one demo analyst, no case records, notes, citations or stored sessions. Pattern searches of the inspected revisions found template placeholders and no live credentials. Pattern searches cannot guarantee absence. Revoke the provider key previously pasted in chat. Verify whether public distribution of these data and artifacts is permitted. Restrict the repo and plan history remediation if necessary. Do not assume deleting a file revokes prior access.

The GitHub checks returned zero deployments, zero workflow runs and no Pages site (404). Render, Railway and Vercel account inventories were unavailable. A deployment created directly on another provider cannot be ruled out. No user infrastructure was altered.

## Audit matrix

The final column refers to local scope. Provider-level checks are separate.

| Task | Incoming | After this continuation |
|---|---|---|
| Resource audit | Partially implemented | Complete and verified. Corrected Windows working set index and measured Linux. |
| Lightweight dataset and profile | Implemented but unverified | Complete and verified against full transaction and feature rows. |
| Authentication and authorization | Partially implemented | Complete and verified for one isolated demo role. |
| Session isolation and writes | Implemented but unverified | Complete and verified for tested routes, including reboot and CSRF. |
| Production CORS and security | Partially implemented | Complete and verified locally. Edge-specific trust still needs hosted checks. |
| Dockerfile | Implemented but unverified | Complete and verified from an isolated upload directory. |
| Vercel configuration | Partially implemented | Implemented but unverified on Vercel. Generated rewrite and clean build verified locally. |
| Database and analytics | Partially implemented | Complete and verified locally with a Docker volume and separate immutable analytics. |
| Environment configuration | Partially implemented | Complete and verified locally, including missing configuration rejection. |
| Render and Railway compatibility | Partially implemented | Implemented but unverified on providers. No account access or deployment approval. |
| Deployment documentation | Partially implemented | Complete and verified against the local build and provider documentation. |
| Regression and production configuration testing | Partially implemented | Complete and verified locally. Production infrastructure checks remain blocked pending approval. |

### Corrections

- Cloud startup requires a hash, a secret, HTTPS, secure cookies, exact origins and hosts, separate state and a verified subset. Removed plaintext access-code fallback. Restricted trusted-proxy handling, avoided caller-selected rate-limit buckets, checked JSON writes and combined per-actor limits. Cloud workers and DuckDB concurrency are bounded. App logs omit bodies and raw query strings.
- The image now uses an explicit file allowlist and drops privileges to UID 10001 after state directory initialization. No SQLite files or environment files were found in /app. The container failed closed without settings. The staging tool emits separate backend and frontend trees and substitutes only a validated hostname. Operations default to persistent storage. The optional free Render blueprint is explicitly ephemeral.
- Authentication failures in production show a retry screen. Sign-out failures no longer imply successful revocation. Corrected provenance in the frontend, API, graph and Copilot. Sign-in, subset warnings and sign-out are tested through a real HTTPS browser proxy using a temporary local certificate. The launcher and theme were retained.
- Verification and resource probes now use isolated configuration copies. Restore checks a digest, refuses unsafe database overwrite and retains original sidecars. The backup’s JSON must be protected with the backup. A checksum alone cannot authenticate a malicious replacement.
- No changes to graph detection, trace allocation, model weights, feature definitions, frozen thresholds or benchmark metrics. All 12 baseline SHA-256 digests matched.

## Data and performance

[Subset inventory](cloud_subset.json) and [resource audit](phase9a_resource_audit.json). The selected subset includes the first two days, events involving the endpoints of transaction 2146 and a deterministic DuckDB account hash bucket. It has 67,384 transactions (0.7089%), 39,806 accounts, 99 alerts and 21,383 simulated session records (31.73%). The split counts are 62,147 training, 2,703 validation and 2,534 test. This selection is biased. Coverage outside the selected dates and accounts is incomplete, and an absent path cannot establish absence of activity.

All 67,384 rows, scores and full-history feature records matched the original by identifier and content in both directions. Both graph orderings agreed. Five scenario files matched byte for byte. Scores and TreeSHAP use frozen original history. Replay INR and channels are synthetic. Original held-out results use 1,384,809 transactions from 9,504,852. Transaction 2146 is an **in-sample** illustration. Its score 98.6439347 is a transaction review priority. No confirmed mule-account labels are available.

| Measurement | Result |
|---|---:|
| Offline data directory at audit | 3,338,432,299 B |
| Full investigations / benchmark features | 620,937,802 / 1,105,913,530 B |
| Windows environment / site packages | 547,933,947 / 543,078,609 B |
| Verified cloud payload, 24 files | 13,284,028 B |
| Payload including final manifest | 13,288,871 B |
| CTGI model / frozen JSON | 213,875 / 10,003 B |
| Staged backend / frontend source before install | 13,458,449 / 325,823 B |
| Final frontend dist | 1,657,599 B |
| Docker image / Linux site packages | 698,995,944 / 364,782,049 B |
| Container analytical data / largest sampled state directory | 11,590,594 / 1,351,152 B |
| Windows full / subset startup through TestClient | 1.995 / 1.409 s |
| Windows peak after four mixed calls, full / subset | 375.29 / 299.75 MiB |
| Final Docker launch to readiness, two starts | 3.845 / 3.637 s |
| Docker restart to readiness, three cycles | 4.205 / 4.104 / 4.175 s |
| Final Linux maximum process high-water mark | 178,004 KiB (173.83 MiB) |

Both Docker runs used 0.5 CPU, 512 MiB memory, no extra swap and one worker. The highest cgroup memory.peak reading across runs was 339,050,496 B (323.34 MiB) on the first run. Shared pages can be charged to other cgroups. Use both process and cgroup figures. No sampled OOM kills. Local readiness includes Docker command and polling overhead and excludes build or registry download. No provider cold start was timed.

| Single Windows probe, milliseconds | Full | Subset |
|---|---:|---:|
| First replay dashboard | 54.8 | 155.2 |
| Warm replay dashboard | 4.4 | 4.5 |
| High alerts | 51.5 | 39.6 |
| First explanation | 178.5 | 71.3 |
| Warm explanation | 101.1 | 29.3 |
| Two hops | 610.0 | 151.6 |
| Five hops, bounded | 476.5 | 148.2 |
| Scenario trace | 36.5 | 30.6 |
| Local Copilot | 171.9 | 74.0 |
| Four mixed requests total | 787.1 | 271.0 |

The measured demo does not require 16 GB RAM or 40 GB storage. A 512 MiB cap worked locally. Allow 1 GB RAM for live headroom and a small persistent volume. These are short synthetic runs without sustained public traffic. SQLite growth, backups, workload concurrency, platform overhead and proxy latency need monitoring.

## Regression evidence

Phase 8 recorded 49 Python and three browser tests. **55 successful test executions** now consist of the original 52, one cloud security test with multiple assertions, and two additional cloud executions of existing browser workflows. These are 53 distinct test definitions. Standalone checks below are excluded from that total.

| Check | Outcome |
|---|---|
| Pipeline and algorithm unittest discovery | 24 passed in 39.362 s |
| Backend unittest discovery including cloud | 26 passed in 30.655 s |
| Offline Playwright | 3 passed in 1.2 min, individual times 15.2, 7.4 and 35.2 s |
| Cloud Playwright against staged Docker | 2 passed in 1.1 min, individual times 17.0 and 32.2 s |
| [Loopback HTTP](phase9a_live.md) | 25 successful requests over two lifecycles in 6.36 s, 322.0 MiB combined peak |
| TypeScript app and test configs, pip check | Passed |
| Production build and staged clean offline npm install/build | Passed. Final Vite build 11.10 s, staged 16.54 s. Main 845.56 kB minified, 252.81 kB gzip. Existing >500 kB chunk warning remains. |
| Offline provenance check / Docker build / missing secrets | Passed, including expected startup rejection. |

One intermediate offline run passed two tests and failed during the Money Trails screenshot. The Vite log recorded a source-edit reload at the same time as Playwright lost its page context. A complete rerun without edits passed. The first cloud run also passed both tests. Final counts exclude repeated runs. The intentionally invalid sign-in and missing transaction generated expected 401 and 404 responses. No known unresolved test failures.

Coverage includes exact searches and pagination, account detail, 2146 explanation, graph expansion, both trace directions, split-and-merge, reported scam, circular transfers, shared-device and payroll controls, replay cutoff, all nine workspaces, scoped evidence links, draft approval, notes, review decisions and export. The INR 13,000 trace terminates at 12,000 with 1,000 unresolved. The 48,000 movement total counts hops and cannot be added to principal. Both benign controls stayed below candidate rules. Payroll showed 121 accounts and 120 events. Cross-actor reads and writes, cross-dataset evidence, missing and mismatched CSRF, logout, oversized payload, insecure scheme, bad origin, rate limiting, four simultaneous explanations, disabled Gemini and restored cases were checked. Browser restarts retained cases and citations with the same session. The offline launcher test blocked external requests.

Local screenshots are under `.cloud-state/offline/` (41) and `.cloud-state/screenshots/` (40). Browser logs are `.cloud-state/offline-final.log` and `.cloud-state/browser-final.log`. The screenshots cover 768, 1366 and 1440 pixel widths and separate Copilot views. Full-resolution screenshots and test databases are excluded from deployment.

## Reproduction from the prepared Windows workspace

Use Python 3.11, installed local dependencies, Node and npm, Chrome, Docker Desktop Linux containers and Git for Windows OpenSSL (or set OPENSSL to its executable). Keep the two browser runs sequential. The live utility writes release_live files, so archive existing outputs first. This run retained Phase 8 results and stored the new measurements as phase9a_live files.

~~~powershell
.venv\Scripts\python -m pip check
.venv\Scripts\python cloud/check_lineage.py
.venv\Scripts\python -m unittest discover -s tests
.venv\Scripts\python -m unittest discover -s backend/tests
.venv\Scripts\python -m backend.tests.live
.venv\Scripts\python cloud/audit_resources.py
.venv\Scripts\python cloud/stage.py qa.example.invalid --name repeat-qa
docker build -t muletrace:9a .cloud-state/repeat-qa/api
Push-Location .cloud-state/repeat-qa/ui
npm.cmd ci --offline --no-audit --no-fund
npm.cmd run build
Pop-Location
Push-Location frontend
npm.cmd run typecheck
npm.cmd run build
npm.cmd test
$env:MULE_E2E_CLOUD='1'
npm.cmd test -- copilot.spec.ts workspace.spec.ts
Remove-Item Env:MULE_E2E_CLOUD
Pop-Location
~~~

The clean install uses a populated npm cache. For an approved connected installation omit --offline. No live Gemini requests, external provider deployment, TLS edge, hosted volume remount, multi-region failover or sustained load test was performed.

## File inventory

- Root Dockerfile, .dockerignore and README.md.
- backend/app/api/v1/data.py, core/config.py, core/security.py, main.py, services/copilot/answer.py and services/graph.py under backend/app, plus backend/tests/test_cloud_security.py.
- cloud/.env.production.example, audit_resources.py, backup_restore.py, prepare.py, railway.json and render.yaml. New cloud/check_lineage.py, serve.py and stage.py.
- frontend/playwright.config.ts, src/main.tsx, src/pages/Validate.tsx and tests/{servers,cloud,copilot.spec,offline.spec,workspace.spec}.ts.
- docs/deployment_readiness.md and docs/phase9a_deployment_report.md marked historical. New docs/phase9a_operations.md.
- reports/cloud_subset.json, phase9a_resource_audit.json, phase9a_live.json, phase9a_live.md and this verification. The ignored cloud manifest disclosure was aligned. The existing Git ignore rules already cover private folders, databases, datasets, models and secrets.

