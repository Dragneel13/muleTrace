# MuleTrace AI architecture

The prepared local release serves a Vite build and FastAPI on one loopback port. The separate development proxy uses the same versioned API. Bounded analytical reads use DuckDB over Parquet. SQLAlchemy persists investigations, traces, playback sessions, human review history and scoped citations in SQLite. The model and graph inputs are immutable during startup and review.

- [Phase 2 feature contract](ctgi_feature_engineering.md) and [frozen model card](model_card.md)
- [Graph and FIFO evidence](graph_engine.md) and [service boundaries](backend_architecture.md)
- [Browser state](frontend_architecture.md), [copilot](copilot_architecture.md) and [staging requirements](deployment_readiness.md)

## Phase 1 architecture

The Python modules under src/data run independently in the order documented in the README. common.py configures DuckDB, disk spill and Zstandard export. stage.py verifies and streams the immutable source. clean.py separates accepted events, rejects, India rows and outcomes. demo.py builds a parallel localized graph and simulated relations. audit.py summarizes source, benchmark and demo separately. Integration tests check the data contract against the full files.

## Future evaluation design

Predict the transaction-level is_laundering outcome at transaction time. A later account review queue could summarize evidence but has no confirmed account-level target here. Never infer guilt from graph proximity.

Use the original accepted benchmark once. Keep India as a reporting slice. Exclude localized copies and all enrichment from fitting and evaluation. Use separate scenario checks for synthetic controls. Split by source calendar time into approximately 70%, 15% and 15% of days.

| Window | Inclusive start | Exclusive end |
| --- | --- | --- |
| Train | 2022-10-07 | 2023-05-20 |
| Validation | 2023-05-20 | 2023-07-07 |
| Test | 2023-07-07 | 2023-08-24 |

The audit reports support per window. Keep tied timestamps together. For future CTGI work use only current observable fields and history strictly before the event. Update graph state after scoring the whole timestamp group. Carry prior observations forward without future edges or outcomes. Keep IDs for joins only. Never include either label, pattern-derived flags, full-period aggregates or complaint outcomes as predictors. Fit preprocessing on training data, choose thresholds on validation, and reserve test for final reporting. If label delays become known, impose an appropriate gap.

Consider precision-recall AUC, precision at review capacity and recall at fixed alert volume. Report unseen-account performance separately. The class skew makes accuracy misleading. Synthetic generator patterns and the UK-heavy currency mix limit transferability. Phase 2 implements offline feature engineering as described in [CTGI](ctgi_feature_engineering.md). Later phases consume these outputs.
