# REST contracts v1

Prefix /api/v1. Swagger at /docs, ReDoc at /redoc and OpenAPI at /openapi.json. Send JSON. Errors include error and request_id. X-Request-ID is present on handled responses. Expect 404 for missing resources, 413 for excessive size, 422 for input errors, 503 for missing assets and 504 for deadlines.

## Read routes

- GET /health, /readiness and /system/info provide liveness, dependencies and supported modes.
- GET /datasets and /datasets/{dataset} describe the investigation projection, synthetic provenance, compatibility, row counts and file modification time. The source quality summary applies to SAML-D.
- GET /dashboard or /dashboard/overview returns overview, daily trends, tiers, alert channels, recent alerts, separate currency volumes, case statuses and saved candidate occurrences. Case and investigation filters use creation times. Saved occurrences can repeat across investigations. day_number is days from 1970-01-01.
- GET /alerts, /alerts/{tid}, /transactions/{tid} and /transactions/{tid}/explanation expose source facts, local patterns and optional TreeSHAP. Explanation factors describe the model, not guilt.
- GET /accounts and /accounts/{account} plus /transactions, /counterparties, /risk and /devices suffixes. Risk and devices return the same bounded profile. Device links describe simulated sender sessions only.

Dataset defaults to benchmark. replay uses simulated INR and channels with original CTGI scores. case0 to case4 are separate graph-only scenarios with no model scores. IDs are scoped by dataset. Naive ISO start/end filters are inclusive to the second. Use a full end-of-day timestamp to include a whole day. ts is seconds from a naive 1970 origin. Search supports q, offset, limit (1-100), sort=timestamp or score, ascending, tier, channel, currency, simulated sender bank and review. Account and counterparty directories use stable account or frequency order. List responses contain items and total.

## Investigations

POST /investigations/network, /expand, /patterns and /clusters return the same complete bounded analysis with id. GET /investigations/{id} retrieves it. Send exactly one account string or transaction integer. Optional fields include dataset, start, end, direction (both, forward, backward), channel, hops (1-5), nodes (2-200), edges (1-500). For expansion supply previous and a selected account, preserve filters and increase limits to allow new edges. Filtering can occur after bounded retrieval. Treat limited, frontier and incomplete as scope warnings. See [graph contracts](investigation_contracts.md) for nested fields.

POST /traces accepts the same inputs with forward or backward direction plus minimum, amount and currency. Account seeds require amount and currency. GET /traces/{id} returns the saved result. Financial values in trace allocations are decimal strings. Terminal plus unresolved equals reported principal. Summing link amounts across hops overstates funds. Cross-currency attribution is excluded.

## Cases and human review

POST /cases with title, dataset, reason, kind (alert, account, transaction, investigation or trace) and string ref. GET /cases supports q, dataset, limit and offset. GET /cases/{id} and /cases/{id}/export return the complete JSON package. PATCH /cases/{id} with reason and status or priority. Available statuses are Open, Under Review, Escalated and Closed. Priorities are Low, Medium and High.

POST /cases/{id}/entities with kind, ref and reason. POST /cases/{id}/notes with reason. POST /cases/{id}/decisions or /alerts/{tid}/reviews with reason and outcome. Use Pending Review, Needs Investigation, No Further Action or Escalated for Review. Specify dataset on alert review. Cases never trigger automatic action.

## Scenarios and evaluation

GET /scenarios lists simulations. GET /scenarios/{index} or its /transactions suffix returns the full chronological analysis. POST /scenarios/{index}/start creates a session showing the initial timestamp. GET /replays/{id} reads the current clock. POST there with action play, pause, seek, step or reset. Speed is simulated seconds per elapsed second. Index is zero-based. Reset affects only this session. Cases 3 and 4 are the shared-device and payroll controls.

GET /evaluation/{section} accepts comparison, ablation, confusion, pr, thresholds, capacity, shap, graph and card. The pr response includes all saved chart curves. Metrics describe synthetic data only.

## Phase 8 additions

The search parameter match defaults to contains. Use match=transaction with q for exact textual transaction IDs and match=account for exact sender or receiver IDs. The account directory applies equality after expanding both endpoints. Leading zeros are significant. Empty q leaves search unrestricted. Unknown modes return HTTP 422.

Answer.decreasing holds signed downward TreeSHAP shifts. The mitigating list holds contextual observations or an explicit statement of insufficient evidence. The evidence endpoint retains its original URL and scope requirements. Responses issued by v2 survive process restarts in the same application database.
