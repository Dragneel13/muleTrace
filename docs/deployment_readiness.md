# MuleTrace AI deployment readiness

**Current decision — keep local.** No public application or cloud resources were created. A static frontend can be built today. Remote use requires backend and identity work first.

## Proposed hosting boundary

Serve the React application from a protected Vercel project. Route same-origin /api/v1/* requests to an authenticated gateway backed by a long-running Python service. Keep the service, analytical stores, case database and model files private. The gateway must authenticate requests and the application must enforce authorization on every read and write. A rewrite alone provides no access control.

### Frontend

1. Use frontend as the Vercel project root and the Vite preset. Pin the tested Node and npm versions, install with npm ci, run npm run build and publish only dist. Keep data, reports, environment files and model artifacts outside the build context. Hash routes already load the root document.
2. Keep the client's default /api/v1/ base and configure an [external rewrite](https://vercel.com/docs/rewrites) from /api/v1/:path* to the authenticated gateway preserving the full API path. The Vite dev proxy only operates locally. Check methods, query strings, download headers and error responses. Disable caching for API and evidence responses. Never route API failures to index.html.
3. An alternative is a dedicated HTTPS API domain with VITE_API_BASE ending in /api/v1/. That requires explicit browser credential handling and an exact origin allowlist including MULE_ORIGIN. Never use wildcard credentials. See [Vite on Vercel](https://vercel.com/docs/frameworks/frontend/vite) and [Vite environment exposure](https://vite.dev/guide/env-and-mode). All VITE_ values are public.
4. Protect preview URLs and isolate staging datasets, users and credentials. Deny production API access to previews. Do not publish a build that silently points to localhost.

### Backend and storage

- Preserve the loopback default. The boundary in backend/app/main.py rejects remote clients and hosts. Add a separately tested hosted configuration with trusted proxy addresses, exact hosts, TLS, request limits and rate limiting. Validate forwarded headers and request framing at the gateway. Changing MULE_ORIGIN alone cannot enable hosting.
- Replace the fixed demo-analyst actor with verified OIDC identity, server-managed sessions, Secure HttpOnly cookies, CSRF defenses and role-based permissions. Bind cases, replay sessions, drafts, citations, exports and audit records to authorized users and organizations. Test access denial between users. Keep approval explicit and record immutable actor and revision history.
- Run FastAPI in a private container or VM sized by load testing DuckDB, XGBoost, graph traversal and SHAP. Mount versioned read-only Parquet, investigation stores, frozen artifacts, configs and evaluation reports at the existing relative paths. Verify checksums and readiness before serving traffic.
- Current MULE_DB points to SQLite. A controlled single-instance staging system needs a durable volume and tested backups. For multi-instance use migrate to managed PostgreSQL with tested schema migrations, transactional locking, backups and restore drills. The current file-path setting cannot simply take a database URL. Migrate the durable citations table and define retention, tenant isolation and snapshot version checks before scaling.
- Use a backend secret manager for database credentials, session keys and any rotated Gemini key. Keep local mode as default. Require explicit consent and the existing redacted category-only provider boundary. Restrict outbound connections and scrub logs, including query parameters and identifiers. Never include secrets in Vercel client variables, source maps or the repository.

## Release gates

Run backend, model and graph regressions, npm run build and npm test. In a protected staging environment verify sign-in, sign-out, authorization failures, scoped citations, case persistence across restarts, replay isolation, exports and provider outage fallback. Check API latency, memory pressure, storage capacity, security headers, audit coverage and restore time. Test rollback of the frontend, API and matching artifact versions together. Require explicit approval before public exposure.

## Phase 8 inspection and capacity proposal

| Item | Local measurement |
|---|---:|
| Complete data directory at inventory time, including test files | 3,332,607,766 bytes |
| Benchmark feature partitions | 1,105,913,530 bytes |
| Investigation store | 620,937,802 bytes |
| Demo store | 266,026,629 bytes |
| Model directory | 1,404,970 bytes |
| Built frontend including fonts | 1,652,017 bytes |
| Combined server and client peak during 25 local requests | 326.44 MiB |

The data rows overlap. Do not sum them. The measured peak is a short sequential smoke test. DuckDB connections are configured for 2 GB and four threads each, and the API permits four synchronous workers. Python arrays, model copies, temporary results and OS cache require headroom beyond those limits.

For an initial **private, low-concurrency staging test** estimate one 4–8 vCPU, 16 GiB Linux VM, one Uvicorn process, at most two concurrent heavy analyses, 40 GiB encrypted SSD for stores and spill, and a separate backed-up persistent database volume. Benchmark simultaneous cold queries, cache misses, SHAP, exports and backup restores before setting service targets. Add queueing and per-user quotas before opening access. Do not claim production capacity. Use Python 3.11 with requirements.txt, including DuckDB 1.4.3, XGBoost 3.0.4, FastAPI 0.115.12 and SQLAlchemy 2.0.41. Revalidate wheels and audit dependencies on the target OS. Node 24 is needed for building the UI only.

### Proposed commands after approval

The following commands have **not been executed for deployment**. First provision protected staging, explicit host validation, a TLS gateway, identity and scoped authorization. See [FastAPI HTTPS](https://fastapi.tiangolo.com/deployment/https/), [CORS](https://fastapi.tiangolo.com/tutorial/cors/) and [Vercel deployment protection](https://vercel.com/docs/deployment-protection). Use a separate reviewed frontend-only checkout containing the approved API rewrite. Do not run a deployment CLI on this repository root.

~~~sh
# On the private VM with read-only release mounts and a writable data/spill
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
export MULE_DB=/srv/muletrace/state/staging.sqlite
export COPILOT_PROVIDER=local
# Set MULE_ORIGIN to the single approved protected HTTPS origin.
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log --no-proxy-headers
# From another shell on the VM
curl -fsS http://127.0.0.1:8000/api/v1/health
curl -fsS http://127.0.0.1:8000/api/v1/readiness
~~~

Keep the API behind the same-host gateway. The existing loopback guard must not be treated as gateway authentication. Health proves process availability. Readiness checks the analyst database, model, partitions, graph, scenarios and demo assets. Neither verifies every file hash. Check reports/release_hashes.json independently. Run the service under a restricted supervisor with managed credentials, log rotation and encrypted backups.

~~~sh
# Approved isolated frontend project only, linked to protected staging
npm ci
npm run typecheck
npm run build
vercel pull --yes --environment=preview
vercel build
vercel deploy --prebuilt
~~~

The [Vercel CLI deployment guide](https://vercel.com/docs/cli/deploy) describes preview deployments. Review the protected preview URL and gateway origin policy before smoke testing. Use a stable staging alias with an exact origin allowlist. Never pass the production flag for this exercise. Roll back by switching the protected alias back to the previous build and restoring matching application, database and artifact versions from a tested snapshot.
