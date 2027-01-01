# Technical architecture

React, TypeScript and Vite provide nine workspaces. FastAPI validates requests. DuckDB reads immutable Parquet and SQLite stores analyst state. The guest package is built by cloud/guest/build.py from the sanitized snapshot. The offline launcher retains the full local ledger.

A transaction enters through the ledger reader in backend/app/repositories/ledger.py. Benchmark scores are precomputed with frozen models. Explanation data comes from the frozen score pipeline. Graph exploration bounds time, nodes and edges. src/graph/evidence.py derives candidate patterns. src/graph/tracing.py allocates principal using chronological FIFO and excludes currency changes. Evidence snapshots are resolved through backend/app/services/copilot/evidence.py and the workflow API. Case writes store scoped snapshots and audit entries. Export reads the authorized case.

The comparison service in backend/app/services/review.py compares adjacent windows against synthetic references. The impact service projects workload from frozen confusion counts. The local Copilot retrieves scoped assertions. Provider use requires explicit configuration. Source timestamps have no specified timezone.
