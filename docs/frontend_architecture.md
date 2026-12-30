# MuleTrace AI | Frontend architecture

Run the two processes described in README from the workspace. Open http://localhost:5173 using localhost so that browser writes use the allowed origin. Vite binds to IPv4 loopback and proxies /api to 127.0.0.1:8000. Keep both processes local. Shared demo identity and synthetic datasets only. Never embed credentials in VITE_API_BASE. Its default is /api/v1/ and it must end in a slash.

## Application boundaries

React Router hash URLs hold namespace, date limits, account, transaction, graph, trace, selected graph item, session and active case through a scoped workspace context. Do not publish URLs containing evidence IDs. Selecting a dataset resets the prior context. The selector on evaluation does not change the frozen benchmark. Server state lives in TanStack Query. Query functions forward AbortSignal. The central client encodes parameters and handles validation and service errors. Immutable resources use namespaced parameters or saved IDs. Cases invalidate cached state after confirmed writes.

frontend/openapi.json was exported from FastAPI. Regenerate types from the frontend directory with node_modules\.bin\openapi-typescript.cmd openapi.json -o src/types/schema.ts. The server allows extra response fields on Result and generic dictionaries on graph payloads. The client refines edge and network types locally. Some nested presentation fields remain dynamically typed.

## Visual and evidence contracts

Inter is bundled locally. Recharts renders overview and scientific plots. Cytoscape is loaded on demand. Each account, transaction and simulated device has a distinct prefixed graph ID. Device connectors are dashed, non-financial links. Smaller graphs use source-relative columns and larger graphs use bounded local layouts. Drag, fit, zoom, filter, highlight and hide are visual only. The keyboard-accessible event table and relationship list provide alternate selection. The topology and backend transaction IDs drive the same inspector. Changing selection never asserts causality between tied timestamps.

D3 horizontal paths use the server's FIFO path parts. Their widths are proportional to attributable amounts with a minimum visible stroke. Accounts repeat by hop, so repeated visits cannot create diagram cycles. Backward paths run from the seed toward earlier sources. Original transaction direction remains in the table. Reported, observed, attributable, terminal and unresolved amounts come from distinct server fields. Do not sum path prefixes.

Replay uses /replays/{key}. The server filters timestamps at the playback clock before recomputing inspect. Only the prefix is rendered. The full-scenario action explicitly leaves replay. Case attachment appears after the full sequence. Independent fixtures have no CTGI prediction. Event times are naive values rendered using epoch arithmetic without browser local conversion. Audit events retain the server's UTC offset.

## Performance and verification

python -m backend.tests.prepare_ui creates optional versioned Parquet alert indexes and full-period immutable dashboard snapshots using the source file modification time and dataset. Current case counts and review statuses stay dynamic. Non-default date ranges use the original DuckDB path and bounded process cache. The display-only PR series uses the pre-existing saved scores joined to evaluation labels offline. It retains both sides of recall changes and checks AP against the frozen result. No training, new predictions or individual labels are served. The original saved display series had two distinct recall values. The original reports were preserved.

Run the Playwright suite with npm.cmd test in frontend. Installed Chrome is required. It launches its own two Uvicorn processes sequentially on 18123, Vite on 15173 and a fresh ignored SQLite file. No test writes to the main case database. A readiness poll may fail briefly during the deliberate process restart. The final invalid transaction request intentionally returns 404.

Limitations include desktop-first layout, contained scrolling for dense tables and sticky bottom inspectors on compact widths. Case search and status filters run before pagination. The attachment picker supports server search and paging. Broad graph results can be truncated. The app has no upload, production authentication, remote serving. See [the contextual copilot](copilot_architecture.md).

## Release build

The Windows launcher serves frontend/dist from FastAPI after the API routes. No Vite dev server is required on the demonstration machine. The replay namespace is the default and explicit links override it. Alerts offer substring and two exact ID filters. Graphs of 16 or more accounts use distance rings around the seed. Above 40 nodes, labels depend on zoom and focus. Hover exposes the underlying identifier. The count of weakly connected components and the subset meeting corroboration rules are displayed separately. At widths up to 960 px the bounded copilot stacks above the investigation.

The typed label map in features/copilot/features.ts is checked against the Python feature translator and frozen registry. Source features retain their original channel meanings in the localized replay. Run npm run typecheck for both the application and browser test configurations. Build before npm test because offline.spec.ts loads the actual bundle.
