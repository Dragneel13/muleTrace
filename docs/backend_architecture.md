# MuleTrace backend | Phase 5

Run from the repository root after Phases 1 through 4. Startup applies additive SQLite schema migrations through v2. The new citations table stores only scoped reference snapshots and context. It does not contain analyst questions. No scoring, training or graph construction occurs. /readiness checks the application analyst, model loading, graph files, all five scenarios, demo account and session files, and each feature partition. It is a lightweight probe, not a checksum verification. Restore the frozen artifacts if missing. Rebuild only graph files with python -m src.graph.builder when necessary. Generate the fixtures with python -m src.graph.investigation.

## Boundaries

FastAPI routers under backend/app/api/v1 delegate bounded graph retrieval and allocation to services/graph.py and existing src.graph code. repositories/ledger.py exposes read-only projections over Parquet and the five fixture timelines. No outcome columns are projected. A request owns its DuckDB connection. No whole-ledger Python materialization is needed. Account searches and dashboard aggregates can still scan millions of rows. The dashboard cache holds 32 immutable aggregates. Lazy explanation caching holds 128 results keyed by dataset, transaction and file modification versions. Model instances are cached by version. Restart after replacing any frozen artifacts as a set.

SQLAlchemy Core models live in db/models.py. Migration 1 uses SQLite user_version. repositories/state.py serializes writes with BEGIN IMMEDIATE. Each table uses a string primary key, indexed owner and dataset, creation timestamp, actor and JSON body. Relationships are checked in the application. PostgreSQL would require a new connection, migration and locking strategy.

| Table | Purpose |
| --- | --- |
| analysts | Local demo identity |
| cases | Title, status and priority |
| entities | Case-owned entity references |
| investigations, traces | Saved requests, graph configuration and analysis |
| evidence | Case-owned immutable snapshots including provenance and artifact time |
| notes, decisions | Analyst submissions |
| reviews | Transaction reviews isolated by dataset |
| audit | Action, reason and prior state when applicable |
| sessions | Playback anchors, speed and play state |

Graph POSTs save bounded snapshots. Case attachments save copies to preserve the inspected evidence. Cases are separate from review state. No automatic escalation. Export returns the case, audit, attached evidence, notes and case decisions. Alert review history is maintained separately. Large case exports and saved graph lists are intended for small demo workloads. There is no background retention policy.

## Local operating envelope

Use only the documented loopback command with proxy headers and access logging disabled. Demo identity is shared by local users. No production authentication or role enforcement exists. Never forward the port, use a reverse proxy or expose this app publicly. Remote deployment requires authentication, per-resource authorization, TLS, secure audit storage and separate security review. Restrict access to the local SQLite files and exports. No upload route, bank connection, adverse action or payment execution exists.

Environment variables are read at import. Set them in PowerShell before launch. backend/.env.example lists defaults and is not automatically sourced. MULE_DB is a SQLite path. MULE_ORIGIN selects one permitted frontend origin. MULE_TIMEOUT is the HTTP response deadline in seconds. MULE_GRAPH_SECONDS limits adjacency retrieval. Four thread-pool workers keep synchronous analytics off the event loop. There is no durable job queue. A 504 does not guarantee a worker stopped or that a write was rolled back. Recheck saved state before retrying. Request bodies allow up to 64 KiB by declared length. Chunked input is rejected. Logs use route templates and request IDs.

The real HTTP harness uses data/http-check.sqlite and a separate loopback socket, stops Uvicorn, closes the database pool and starts another server in the same Python process. It preserves raw JSON responses in data/http-responses and records timings in reports/backend_evaluation.json. It does not modify the default application database. The benchmark includes startup checks and one request sequence, not load testing.
