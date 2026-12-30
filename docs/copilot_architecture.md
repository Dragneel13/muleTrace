# Evidence copilot

The panel builds a typed scope from the URL and paused replay. History stays in memory for up to eight turns per scope and twenty scopes. Closing the panel or changing datasets clears it. Each question stands alone. Use a suggested question if a paraphrase fails.

FastAPI validates Scope and Ask, resolves dataset-scoped saved objects and graph focus, checks event windows and restricts replay to the earlier of the requested and server clocks. Replay motifs are recomputed from visible events. A question selects a fixed intent. Only the server selects read operations on the ledger, TreeSHAP service, bounded graph, saved trace, case snapshots, provenance and frozen comparison report. Unknown intents and missing selections receive guidance. The retrieval deadline is cooperative between operations. It cannot cancel an in-flight database query.

## Contracts under /api/v1/copilot

- GET status reports local default, provider availability by configuration and item cap. Availability does not check remote credentials.
- POST query, summarize and report accept context, question and optional cloud flag. Responses include observations, scoped evidence links, factors, gaps, limitations, provenance and next steps.
- GET evidence/{eid} requires dataset and scope. IDs hash normalized context, kind, reference and observation. SQLite schema v2 persists immutable references and typed scope in citations. Duplicate kind and reference pairs share one citation per answer. GET recomputes both digests and revalidates dataset, window, saved resources and playback cutoff. Rewinding invalidates references beyond the current clock until replay advances. References issued before v2 must be regenerated. Conversation history remains transient. Replay references stay in the cutoff view.
- POST approve requires context, approved=true and a matching regenerated draft revision. Only this explicit action appends a note and audit entry. No status change, autonomous attachment or banking action is available. Repeated approvals can create duplicate notes.

Decimal checks enforce terminal sums and principal conservation. CTGI scores must agree with the explanation service. SHAP contributions describe the source model margin. Account priority is a local graph heuristic. No account guilt labels are available. Reports count distinct event IDs within the latest bounded attachments and exclude free-text notes and attachment reasons.

## Provider boundary

Local templates determine every claim. Optional [Google Gen AI SDK](https://github.com/googleapis/python-genai) receives only an intent and a sequence of category names after server configuration and analyst opt-in. Category counts can be inferred. No free text, hidden labels, transaction values, IDs or credentials are included in the prompt. Only a complete permutation of evidence indices is accepted. Output with extra claims or malformed indices, missing configuration, timeout and quota errors yield local-fallback. A draft remains in deterministic order for approval. Never enter credentials in questions or case data.

Defaults are 600 question characters, 16 evidence items and 8 seconds per retrieval budget and provider request. Environment limits clamp to 1–32 items and 0.1–20 seconds. Keep this single-process prototype on loopback. Scope checks do not provide user authentication. See the README for startup and the [evaluation](../reports/copilot_evaluation.md) for measured coverage.

## Interpretation

Ordered intent matching covers common paraphrases and routes sensitive action requests to refusal. Values for all 72 source predictors use the frozen source channel order and role definitions. A positive or negative contribution is on the model margin. A missing feature can lower that margin without establishing legitimate activity. Recurring relationships, device sharing and batch payments require corroboration. The assistant cannot confirm mule status. Timestamps are source time without a timezone assertion.

Read operations produce durable citation metadata only. Case writes remain restricted to explicit draft approval. Stored references are snapshots, not fresh recomputations of scores. They must be versioned or invalidated before changing underlying artifacts. Retain the same immutable release with the database. No automatic deletion or retention policy runs locally.
