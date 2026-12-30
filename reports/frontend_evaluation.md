# Phase 6 | Local browser verification

Nine React workspaces connected to /api/v1. See [architecture and semantics](../docs/frontend_architecture.md) and [startup commands](../README.md).

Page | 1366 x 768 | 1440 x 900
--- | --- | ---
overview | [PNG](screenshots/1366/overview.png) | [PNG](screenshots/1440/overview.png)
alerts | [PNG](screenshots/1366/alerts.png) | [PNG](screenshots/1440/alerts.png)
network | [PNG](screenshots/1366/network.png) | [PNG](screenshots/1440/network.png)
trails | [PNG](screenshots/1366/trails.png) | [PNG](screenshots/1440/trails.png)
accounts | [PNG](screenshots/1366/accounts.png) | [PNG](screenshots/1440/accounts.png)
cases | [PNG](screenshots/1366/cases.png) | [PNG](screenshots/1440/cases.png)
demo | [PNG](screenshots/1366/demo.png) | [PNG](screenshots/1440/demo.png)
evaluation | [PNG](screenshots/1366/evaluation.png) | [PNG](screenshots/1440/evaluation.png)
data | [PNG](screenshots/1366/data.png) | [PNG](screenshots/1440/data.png)

## Observations

Chrome Playwright ran one complete scenario in 36.2 seconds, 49.2 seconds including setup and teardown. Real local Uvicorn PID 23812 was stopped. PID 33044 reopened the same isolated SQLite file. The reviewed allocation note and decision persisted. Readiness polling transiently failed during restart. A requested invalid transaction returned 404 as intended. No uncaught browser page errors were recorded.

The test exercised overview counts, queue navigation, tier filter and search, lazy explanation, account navigation, expansion, graph-to-timeline and timeline-to-graph selection, both trace directions, the INR 12,000 split/merge, saved evidence, five replays, all playback controls, benign outcomes, evaluation, catalogue, namespace switching, empty and error states. Page width was checked at both capture sizes and on overview at 1024. Wide tables scroll inside their containers. The captures are viewport images. This is not a complete keyboard or mobile accessibility audit.

TypeScript and Vite production build passed (2,933 modules, 12.16 s Vite build time). Entry JavaScript 823.99 kB (245.41 kB gzip), lazy graph workspace 464.95 kB (149.56 kB gzip). Vite warns about the entry chunk exceeding 500 kB. Prior tests passed: 24 pipeline and graph tests, 5 backend test groups.

## Local handler timing (milliseconds)

Dataset | Handler | Original first | Original repeat | Optimized first | Optimized repeat
--- | --- | --- | --- | --- | ---
Benchmark | Dashboard | 3579.66 | 6.39 | 24.32 | 6.33
Benchmark | Alerts | 5085.30 | 4938.33 | 255.60 | 172.74
Localized | Dashboard | 3752.81 | 6.69 | 9.93 | 5.31
Localized | Alerts | 5578.69 | 5305.45 | 166.81 | 171.79

[Original](ui-before.json) and [optimized](ui-after.json). Direct FastAPI handler timings on this laptop, one first and one repeat call per fresh process, without clearing OS caches. They exclude HTTP transport and offline materialization. Full range and ascending first alert with limit one. Equality checks normalize list order and round floating values to two decimal places. Different filters, cold disks and concurrent requests can differ. Materialized data is optional and timestamp-versioned. Custom ranges still use DuckDB.

The original frozen PR sample only had two distinct recall coordinates. The supplementary display series retained recall transitions on 1,384,809 existing test scores and reproduced frozen AP 0.999372965410553 exactly. No retuning. Context reduced false positives from seven to two while misses rose from four to eight at separate thresholds. These synthetic results cannot validate real banking performance.

## Remaining scope

Shared local analyst, no remote deployment. Compact inspectors use sticky lower panels. Case status filtering is page-local, attachment selector shows up to 100 cases. Graph expansion can reposition nodes and truncate paths. A saved scenario transaction uses full fixture context after playback completes. No uploads, bank actions or copilot.
