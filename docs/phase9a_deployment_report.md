> **Historical assessment.** For current pricing, security settings and deployment commands use the [operator guide](phase9a_operations.md) and [measured verification](../reports/phase9a_verification.md). Earlier readiness statements and upload instructions below are superseded.

# MuleTrace AI — Phase 9A Deployment Preparation Report

**Status:** Complete — Ready for hosting selection & Phase 9B approval.  
**No cloud resources were purchased, no credentials were uploaded, and no public application was exposed.**  
**Offline application:** Fully preserved (`MULE_MODE=local` default, loopback-only, 12/12 frozen artifact hashes verified with zero drift).

---

## 1. Resource Audit & Capacity Verdict

Measured via [`cloud/audit_resources.py`](../cloud/audit_resources.py) (raw data in [`reports/phase9a_resource_audit.json`](../reports/phase9a_resource_audit.json)) on Python 3.11.9, DuckDB 1.4.3, XGBoost 3.0.4, FastAPI 0.115.12.

### Disk Usage & Artifact Sizes

| Component | Full Offline (9.5M rows) | Cloud Subset Profile |
|---|---:|---:|
| `data/` total (incl. raw/spill/test) | 3,338,174,251 B (3.11 GiB) | — |
| `data/investigations/` | 620,937,802 B (592.17 MiB) | Included in bundle |
| `data/demo/` | 266,026,629 B (253.70 MiB) | Included in bundle |
| `data/features/benchmark/` | 1,105,913,530 B (1,054.68 MiB) | Included in bundle |
| `artifacts/models/` | 1,404,970 B (1.34 MiB) | CTGI.ubj + frozen.json |
| `reports/` | 9,175,160 B (8.75 MiB) | Original benchmark JSONs |
| **Total `.cloud-data/` bundle (24 verified files + manifest)** | — | **13,288,870 B (12.67 MiB)** |
| `backend/app/` + `src/` code | 497,535 B (0.47 MiB) | 497,535 B (0.47 MiB) |
| `frontend/dist/` (incl. Inter fonts) | 1,657,023 B (1.58 MiB) | 1,657,023 B (1.58 MiB) |
| Python `site-packages` (local `.venv`) | 543,078,609 B (517.92 MiB) | **~357.5 MiB est.** *(drops ~160.4 MiB)* |

**Dropped from cloud container (`cloud/requirements.txt`):** `scikit-learn` (46.26 MiB), `matplotlib` (27.76 MiB), `PIL` (15.52 MiB), `fontTools` (11.85 MiB), `cryptography` (10.86 MiB), `google-genai` (9.60 MiB), plus `xgboost` switched to `xgboost-cpu`.  
`src/models/train.py` was refactored to lazy-import `scikit-learn` and `threadpoolctl` only during Logistic training so `src.models.predict.Engine` runs cleanly without training dependencies.

### Runtime Memory, Startup Time & Query Performance

| Metric | Full Offline (DuckDB 2 GB / 4 thr) | Cloud Subset (DuckDB 256 MB / 1 thr) |
|---|---:|---:|
| Cold import time | 8.48 s | 8.61 s |
| Cold import + FastAPI startup | 9.07 s | 8.79 s |
| Peak RSS after startup | 165.97 MiB | 165.78 MiB |
| Peak RSS after sequential suite | 402.86 MiB | **285.84 MiB** |
| Peak RSS after 4× concurrent mixed load | 449.62 MiB | **371.16 MiB** |
| `readiness` | 569.4 ms | 672.4 ms |
| `dashboard_replay` (cold / warm) | 133.4 / 18.1 ms *(snapshot)* | 617.9 / 22.3 ms *(live)* |
| `dashboard_benchmark` (cold) | 23.2 ms *(snapshot)* | 503.9 ms *(live)* |
| `alerts_high_top25` | 242.1 ms | 258.7 ms |
| `tx_detail_2146` | 1,376.6 ms | **493.1 ms** |
| `shap_2146` (cold / warm) | 794.0 / 405.6 ms | **382.4 / 145.4 ms** |
| `account_1009483043` | 1,011.0 ms | **502.0 ms** |
| `graph_1hop_2146` | 1,164.2 ms | **416.6 ms** |
| `graph_2hop_2146` | 3,889.2 ms | **1,617.2 ms** |
| `graph_5hop_2146` | 3,300.8 ms | **1,672.0 ms** |
| `trace_case1` | 1,040.3 ms | 995.7 ms |
| `scenarios_all` | 20.8 ms | 22.7 ms |
| `copilot_2146` | 999.2 ms | **418.5 ms** |
| `evaluation_comparison` | 18.5 ms | 24.0 ms |
| `concurrent_4x_mixed` (wall time) | 4,313.9 ms | **2,991.9 ms** |

> **Performance fix discovered during audit:** `Ledger` previously loaded scenario JSON fixtures (`case0`–`case4`) via DuckDB `executemany`, taking **13,001 ms** on `case4` and causing Copilot `504 Deadline exceeded`. Switching to `read_json_auto` reduced `case4` load time to **71.5 ms (~182× faster)** and fixed `test_controls` (now **3.03 s** total).

### Capacity Verdict: Are 16 GiB RAM / 40 GiB Storage Necessary?

**No — not for the lightweight cloud demo.**
- Storage needed for data + model + reports is **12.67 MiB** (0.03% of 40 GiB). A **1 GiB persistent volume** leaves >90% headroom for SQLite cases, citations, and backups.
- Peak RAM under 4× concurrent mixed load is **371.16 MiB** (2.3% of 16 GiB), and **285.84 MiB** under sequential browsing.
- **Practical sizing:**
  - **Minimum:** **512 MB RAM / 0.5 vCPU** (with `MULE_DUCKDB_MEMORY_LIMIT=256MB`, `MULE_DUCKDB_THREADS=1`, `--workers 1`, `anyio` thread limit = 2). Works for single-presenter/low-concurrency demos, with ~100–140 MiB headroom before Linux container overhead.
  - **Recommended for live jury demos:** **1 GiB RAM / 0.5–1 vCPU** + **1 GiB persistent volume** — eliminates OOM risk during concurrent judge exploration.
- Keep the **offline 9.5M application on your laptop** for the full-scale demo.

---

## 2. Lightweight Cloud Profile (`synthetic-subset-v1`)

Built and verified via [`cloud/prepare.py`](../cloud/prepare.py); manifest stored in [`.cloud-data/subset.json`](../.cloud-data/subset.json) and [`reports/cloud_subset.json`](../reports/cloud_subset.json). Fixed a bug in `cloud/prepare.py` that expected 100% `sessions.parquet` coverage (actual full-dataset coverage is 30.96%; subset coverage is 31.73%), and added `reports/dataset_audit.json` plus full provenance metadata.

| Property | Value |
|---|---|
| Total subset transactions | **67,384** *(0.7089% of 9,504,852 full SAML-D rows)* |
| Unique accounts | **39,806** |
| High-tier alerts | **99** *(93 train, 3 validation, 3 test — includes alert `2146` with 643 history events for `1009483043`)* |
| Medium / Low transactions | **24,054** / **43,231** |
| Simulated device sessions | **21,383** *(31.73%, zero duplicates, 100% key-aligned)* |
| Feature partitions | `train`: 62,147 · `validation`: 2,703 · `test`: 2,534 |
| Date span | `2022-10-07 10:35:19` → `2023-08-23 10:47:33` |
| Synthetic scenarios | All 5 (`case0`–`case4`) |
| ML model & explainability | Frozen CTGI (`CTGI.ubj`) + live TreeSHAP |
| Graph coverage | `graph_complete: false` (explicitly disclosed in API responses and UI banner) |
| Score source | Original full-history frozen CTGI features (precomputed on full 9.5M dataset) |
| Benchmark evaluation tab | Preserves original full **9,504,852-row** evaluation metrics separately (`benchmark_scope` disclosed) |
| Checksum verification | 24/24 files verified by [`cloud/verify_bundle.py`](../cloud/verify_bundle.py) |

All 9 workspaces (Overview, Risk Alerts, Network Explorer, Money Trails, Accounts, Cases, Demo Replay, Model Evaluation, Data Management) and Copilot work against the real FastAPI + DuckDB + XGBoost backend.

---

## 3. Security Architecture Implemented

| Control | Implementation |
|---|---|
| Mode isolation | `MULE_MODE=local` (default) preserves loopback-only offline behavior untouched. `MULE_MODE=cloud` enables full security boundary and fails closed on missing config. |
| Authentication | `POST /api/v1/auth/login` verifies demo access code via **PBKDF2-HMAC-SHA256** (260,000 iterations) + constant-time `hmac.compare_digest`. Generates `MULE_ACCESS_CODE_HASH` via [`cloud/hash_password.py`](../cloud/hash_password.py). |
| Session storage | Server-side `auth_sessions` table in SQLite stores **only HMAC-SHA256 token digests** (never raw tokens). Cookies are `HttpOnly; Secure; SameSite=Lax` (configurable to `None` for cross-origin). |
| Isolated analyst sessions | Each login mints a unique `analyst-<hex>` identity. `state.py` enforces per-actor isolation via `ContextVar` on cases, entities, notes, decisions, reviews, investigations, traces, replay sessions, citations, and audit records. Cross-session reads/writes return `404` (prevents enumeration). |
| Actor-scoped Copilot citations | Cloud-mode citation IDs hash `[actor, scope, kind, ref, observation]` so two analysts querying identical evidence never collide or read each other's citations. |
| CSRF protection | Mutating requests (`POST`/`PATCH`/`PUT`/`DELETE`, except `/auth/login`) require `X-CSRF-Token` matching the session token (constant-time check). Stored only in browser memory, never `localStorage`. |
| Restricted CORS & Host allowlist | Exact `MULE_ALLOWED_ORIGINS` (no wildcards with credentials) and exact `MULE_ALLOWED_HOSTS`. Rejects mismatched hosts/origins with `403`. |
| HTTPS & Security headers | Rejects `X-Forwarded-Proto: http` when `MULE_TRUST_PROXY=true` & `MULE_FORCE_HTTPS=true`. Emits `HSTS`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`, `CSP: default-src 'none'`. |
| Rate limiting | Thread-safe sliding-window limiter: login `10 / 5 min / IP`, writes `30 / min / session`, reads `120 / min / session`. Returns `429` with `Retry-After`. |
| Input validation & docs | Strict Pydantic (`extra='forbid'`), 64 KiB body cap, 4 KiB query cap, `/docs`, `/redoc`, and `/openapi.json` disabled in cloud mode. |
| Safe logging | Structured JSON logs include `id`, `status`, `method`, `route`, `ms` only — no query strings, cookies, tokens, or PII. |
| Gemini lock | Double-locked: stays disabled unless `COPILOT_PROVIDER=gemini` **AND** `COPILOT_ALLOW_CLOUD_LLM=true` **AND** valid `GEMINI_API_KEY` + `GEMINI_MODEL`. Verified by test. |
| SQLite concurrency | Cloud mode enables `PRAGMA journal_mode=WAL`, `busy_timeout=10000`, `synchronous=NORMAL`, `foreign_keys=ON`. Local DB remains untouched at `user_version=2`. |

Frontend changes ([`frontend/src/api/client.ts`](../frontend/src/api/client.ts), [`frontend/src/main.tsx`](../frontend/src/main.tsx), [`frontend/src/pages/Validate.tsx`](../frontend/src/pages/Validate.tsx), [`frontend/src/styles/app.css`](../frontend/src/styles/app.css)) render the theme-matched sign-in gate and cloud subset banners **only when the backend reports `auth_required: true` / `subset`**, leaving the offline UI identical.

---

## 4. Deployment Configuration Files Prepared

| File | Purpose |
|---|---|
| [`Dockerfile`](../Dockerfile) | Multi-stage Python 3.11-slim image, non-root `muletrace` user, `cloud/requirements.txt`, bundles only `.cloud-data/` (~12.7 MiB), runs `verify_bundle.py` at build time, `HEALTHCHECK`, single Uvicorn worker. |
| [`.dockerignore`](../.dockerignore) | Excludes full 3.3 GB `data/`, `.venv/`, `node_modules/`, `*.zip`, secrets, tests, frontend; keeps only required backend code and `.cloud-data/`. |
| [`frontend/vercel.json`](../frontend/vercel.json) | Vite preset, `npm ci` + `npm run build`, `/api/v1/:path*` external rewrite template (placeholder destination), `no-store` API caching, security headers. |
| [`cloud/.env.production.example`](../cloud/.env.production.example) | Complete production env template with zero secrets (allowlisted in `.gitignore`). |
| [`cloud/render.yaml`](../cloud/render.yaml) | Render Blueprint template for Starter (0.5 vCPU, 512 MB RAM, 1 GB persistent disk, Singapore, `autoDeploy: false`). |
| [`cloud/railway.json`](../cloud/railway.json) | Railway Dockerfile deploy config template (`/api/v1/health`, 1 replica). |
| [`cloud/verify_bundle.py`](../cloud/verify_bundle.py) | SHA-256 + byte-size verification for `.cloud-data/subset.json`. |
| [`cloud/hash_password.py`](../cloud/hash_password.py) | Interactive CLI to generate `MULE_ACCESS_CODE_HASH`. |
| [`cloud/backup_restore.py`](../cloud/backup_restore.py) | Online SQLite backup, SHA-256 + `PRAGMA integrity_check` verification, and atomic rollback/restore (with closed connections safe on Windows & Linux). |
| [`cloud/audit_resources.py`](../cloud/audit_resources.py) | Reproducible resource, RAM, and latency audit script. |
| [`.gitignore`](../.gitignore) | Verified ignoring `.cloud-data/`, `.cloud-state/`, `.env*`, `*.zip`, `*.parquet`, `artifacts/`, `*.sqlite*`, `frontend/dist/`. Allows `cloud/.env.production.example` and `backend/.env.example`. |

---

## 5. Hosting Comparison (Current Pricing Verified 2026)

### Backend Hosting: Render vs. Railway

| Plan | Monthly Cost | CPU / RAM | Persistent Storage | Cold Start / Sleep | Verdict for MuleTrace Demo |
|---|---:|---|---|---|---|
| **Render Free** | $0/mo | 0.1 vCPU / 512 MB | **None** *(ephemeral)* | Sleeps after 15 min idle (~50–60 s wake) | **Not reliable** for persistent cases or live demos; ephemeral smoke test only. |
| **Render Starter** | **$7.25/mo** *($7 compute + $0.25/GB disk)* | 0.5 vCPU / 512 MB | 1 GB disk ($0.25/GB-mo) | Always-on (no sleep) | **Best fixed-price budget option.** Tight RAM margin during 4× concurrent spikes (371 MiB measured peak + Linux overhead); fine for 1–2 users. |
| **Render Standard** | **$25.25/mo** *($25 compute + $0.25/GB disk)* | 1 vCPU / 2 GB | 1 GB disk ($0.25/GB-mo) | Always-on (no sleep) | Very safe headroom, highest cost for a student hackathon. |
| **Railway Free** | $0/mo *(limited credit)* | Up to 1 vCPU / 0.5 GB | 0.5 GB volume | Sleeps when idle | Ephemeral/trial only; credits deplete quickly. |
| **Railway Hobby** | **$5/mo minimum** *(includes $5 usage credit; billed per second)* | Up to 48 vCPU / 48 GB (metered: $20/vCPU-mo, $10/GB-mo) | 1 GB volume ($0.15/GB-mo) | Always-on (no sleep) | **Best recommended option overall!** Idle Python app (~0.3 GB RAM, ~0.05 vCPU avg) costs **~$5–$8/mo total** while allowing seamless burst above 512 MB up to 1+ GB during jury demos without OOM! |
| **Railway Pro** | $20/mo minimum | Up to 1,000 vCPU / 1 TB | 1 TB volume ($0.15/GB-mo) | Always-on | Unnecessary for hackathon scale. |

### Frontend Hosting: Vercel
- **Hobby ($0/mo):** Serves the **1.58 MiB** static `frontend/dist/` bundle cleanly via CDN with HTTPS and `/api/v1/:path*` external rewrite to the backend. (Check Vercel Deployment Protection settings if preview URLs must be password-gated.)
- **Pro ($20/mo/seat):** Not required unless team collaboration or stricter org protection controls are needed.

### Recommended Stack & Estimated Cost
- **Frontend:** Vercel Hobby (**$0/mo**) with same-origin `/api/v1/:path*` rewrite → enables `SameSite=Lax; Secure; HttpOnly` cookies cleanly.
- **Backend:** **Railway Hobby (~$5–$8/mo)** with a **1 GB persistent volume** mounted at `/srv/muletrace/state` *(or **Render Starter + 1 GB disk at $7.25/mo** if you prefer a strict fixed monthly cap with zero metered surprise).*
- **Copilot:** Local deterministic mode (**$0/mo**, Gemini disabled).
- **Total estimated monthly cost:** **$5–$8/mo** (vs. costly 16 GiB / 40 GiB VM).

---

## 6. Verification Results

| Check | Result |
|---|---|
| Core unit tests (`tests/`, 24 tests) | **24 / 24 passed** (196.0 s) |
| Backend + Copilot + Release + Cloud Security (`backend.tests`, 26 tests) | **26 / 26 passed** (91.4 s) |
| Frozen release artifact hashes (`reports/release_hashes.json`) | **12 / 12 verified, drift = 0** |
| Cloud subset bundle checksums (`cloud/verify_bundle.py`) | **24 / 24 verified (13,284,028 B)** |
| Frontend `npm.cmd run typecheck` | **Passed (0 errors)** |
| Frontend `npm.cmd run build` | **Passed (`dist/` built in 40.3 s)** |
| Auth, CSRF, Host/Origin/HTTPS enforcement, rate limits (429) | **Passed** |
| Isolated analyst sessions (cases + Copilot citations) | **Passed** (cross-session returns `404`) |
| Gemini disabled without `COPILOT_ALLOW_CLOUD_LLM=true` | **Passed** |
| SQLite online backup, SHA-256 check, atomic restore, persistence | **Passed** |
| Windows offline launcher (`Start/Stop MuleTrace.cmd`, backup & migration) | **Passed** |
| `.gitignore` protection check | **Passed** |
| Docker image build | **Not executed locally** — sandbox blocked Docker Desktop pipe (`npipe:////./pipe/docker_engine`). Test locally via command below before Phase 9B. |
| Playwright browser E2E (`frontend/tests`) | **Not re-run in this pass** — run before Phase 9B cutover. |

---

## 7. Backup, Restore & Rollback Procedures

```powershell
# 1. Create a verified online SQLite backup (safe while app runs)
.\.venv\Scripts\python.exe cloud/backup_restore.py backup `
  --db /srv/muletrace/state/cloud.sqlite `
  --out-dir /srv/muletrace/state/backups

# 2. Verify backup SHA-256 and SQLite integrity
.\.venv\Scripts\python.exe cloud/backup_restore.py verify `
  --backup /srv/muletrace/state/backups/<backup-file>.sqlite

# 3. Restore (STOP the backend service first!)
.\.venv\Scripts\python.exe cloud/backup_restore.py restore `
  --backup /srv/muletrace/state/backups/<backup-file>.sqlite `
  --db /srv/muletrace/state/cloud.sqlite `
  --safety-dir /srv/muletrace/state/backups
```

**Rollback strategy:**
1. Keep tagged Docker images / previous Railway or Render release IDs alongside matching `subset.json` manifest versions.
2. On Vercel, roll back instantly by re-promoting the previous deployment alias.
3. On the backend, stop the service, redeploy the previous container tag, and (only if schema/data changed) restore the matching pre-release SQLite backup above.

---

## 8. Exact Phase 9B Deployment Commands *(Do NOT run until approved)*

```powershell
# 0. Pre-flight: build and smoke-test Docker image locally (outside sandbox)
docker build -t muletrace-cloud:phase9a .
python -c "import secrets; print(secrets.token_urlsafe(48))"  # -> MULE_SESSION_SECRET
python cloud/hash_password.py                                 # -> MULE_ACCESS_CODE_HASH

# 1. Local container smoke test (ephemeral test volume)
docker run --rm -p 127.0.0.1:8000:8000 `
  -e MULE_SESSION_SECRET="<generated-secret>" `
  -e MULE_ACCESS_CODE_HASH="<generated-hash>" `
  -e MULE_ORIGIN="http://127.0.0.1:5173" `
  -e MULE_ALLOWED_ORIGINS="http://127.0.0.1:5173" `
  -e MULE_ALLOWED_HOSTS="127.0.0.1,localhost" `
  -e MULE_FORCE_HTTPS="false" `
  -e MULE_COOKIE_SECURE="false" `
  muletrace-cloud:phase9a

# 2A. Option A (Recommended): Deploy backend via Railway CLI (uploads .cloud-data via .dockerignore)
railway login
railway init
railway volume add --mount-path /srv/muletrace/state
# Set env vars from cloud/.env.production.example in Railway Variables dashboard
railway up --dockerfile Dockerfile

# 2B. Option B: Deploy backend via Render Blueprint (requires supplying .cloud-data/ to build)
# See Section 9 blocker #2 regarding .cloud-data/ and gitignored artifacts.

# 3. Frontend on Vercel (after updating frontend/vercel.json rewrite destination to live HTTPS backend URL)
cd frontend
npm ci
npm run typecheck
npm run build
npx vercel login
npx vercel link
npx vercel pull --yes --environment=preview
npx vercel build
npx vercel deploy --prebuilt
```

---

## 9. Required Accounts, Environment Variables & Remaining Blockers

### User Accounts Needed (Phase 9B)
- **GitHub** (private repository for source code — *do not commit `data/`, `.cloud-data/`, secrets, or `*.sqlite`*).
- **Railway** *(recommended)* or **Render** account + billing method for persistent disk / always-on compute.
- **Vercel** account (Hobby tier sufficient).

### Required Secret / Environment Variables (Backend Secret Manager)
- `MULE_MODE=cloud`
- `MULE_SESSION_SECRET` (random ≥ 32 chars)
- `MULE_ACCESS_CODE_HASH` (PBKDF2 hash from `cloud/hash_password.py`)
- `MULE_ORIGIN` (exact Vercel HTTPS URL)
- `MULE_ALLOWED_ORIGINS` (exact comma-separated HTTPS origin allowlist)
- `MULE_ALLOWED_HOSTS` (exact backend hostname, plus forwarded host if required by proxy)
- `MULE_DB=/srv/muletrace/state/cloud.sqlite`
- `COPILOT_PROVIDER=local` and `COPILOT_ALLOW_CLOUD_LLM=false` (keep Gemini off)

### Remaining Phase 9B Blockers Before Live Exposure
1. **Docker build verification:** Docker Desktop engine was inaccessible inside this sandbox; run `docker build -t muletrace-cloud:phase9a .` on your machine to confirm the Linux wheel build (`xgboost-cpu==3.0.4`, `duckdb==1.4.3`, etc.) succeeds cleanly.
2. **`.cloud-data/` delivery mechanism:** Because `.cloud-data/` is gitignored, `railway up` from your local workspace works out of the box (using `.dockerignore`), whereas a GitHub-triggered Render build will NOT see `.cloud-data/` unless you fetch the verified 12.7 MiB bundle from a private release asset / object store during build (or push a dedicated private deploy branch/registry image).
3. **Rewrite placeholder:** Replace `REPLACE_WITH_PRIVATE_BACKEND_ORIGIN.example.invalid` in [`frontend/vercel.json`](../frontend/vercel.json) with your actual HTTPS backend origin once provisioned.
4. **Forwarded `Host` header check:** Verify in staging whether Vercel's external rewrite sends the backend's hostname or the Vercel hostname as `Host`, and list that exact hostname in `MULE_ALLOWED_HOSTS`.
5. **Playwright E2E check:** Re-run `frontend` Playwright tests against the updated local UI (`auth_required: false` path) and run a staging smoke test of sign-in, cross-session isolation, persistence across container restart, Copilot, and sign-out.
6. **Optional future hardening:** Single-process in-memory rate limiting resets on container restart (acceptable for a single-replica demo); migrate to Redis/PostgreSQL only if scaling to multiple replicas. Also consider pinning `MULE_ACCESS_CODE_HASH` rotation + automated off-box backup snapshots after the hackathon.

---

## 10. Selected Free-Tier Stack Addendum ($0/mo, No Credit Card)

**Selection:** **Render Free (backend, Docker) + Vercel Hobby (frontend, static)** — **$0/month, no credit card required.**

Why this over other free tiers:
- **Koyeb Free** requires a credit card with a temporary **$29 pre-authorisation hold**.
- **Hugging Face Spaces (CPU Basic)** offers more RAM (16 GB / 2 vCPU, free) but free personal accounts face varying eligibility restrictions for custom Docker Spaces, and storage is still ephemeral.
- **Render Free** accepts standard Dockerfiles with **no card required**, HTTPS built-in, and 750 free instance hours/month (enough for 1 continuous service).

### Honest Free-Tier Trade-offs (Disclosed in App)
1. **Sleep / cold start:** Spins down after 15 minutes idle; waking takes **~50–60 seconds**. Open `/api/v1/health` ~2 minutes before starting a live demo.
2. **Ephemeral SQLite storage:** Render Free cannot attach a persistent disk, so cases/sessions reset when the container sleeps or restarts. `MULE_EPHEMERAL_STORAGE=true` displays a notice in the app header banner so users and judges are never misled.
3. **Tight RAM (512 MB / 0.1 vCPU):** `cloud/render.yaml` caps DuckDB at `192MB` / `1` thread and tightens rate limits (`60` reads/min, `20` writes/min). Sequential browsing measured **285.84 MiB peak**; avoid heavy simultaneous stress tests on Free tier.

### Exact Free-Tier Deployment Commands (Run After Your Approval)

```powershell
# 1. Build the lightweight image locally (includes .cloud-data/ via .dockerignore, zero git bloat)
docker build -t ghcr.io/<your-github-username>/muletrace-api:free-v1 .

# 2. Push to private GitHub Container Registry (free for private repos)
# (Create a classic PAT with write:packages scope; keep it secret!)
docker login ghcr.io -u <your-github-username>
docker push ghcr.io/<your-github-username>/muletrace-api:free-v1

# 3. Generate backend secrets (paste ONLY into Render Environment dashboard)
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
.\.venv\Scripts\python.exe cloud/hash_password.py

# 4. In Render Dashboard (Free Hobby workspace, no credit card):
#    New -> Web Service -> Existing Image -> ghcr.io/<your-github-username>/muletrace-api:free-v1
#    Region: Singapore | Instance Type: Free ($0/mo) | Health Check Path: /api/v1/health
#    Add env vars from cloud/render.yaml (MULE_MODE=cloud, MULE_EPHEMERAL_STORAGE=true,
#    MULE_DB=/tmp/muletrace-state/cloud.sqlite, MULE_DUCKDB_MEMORY_LIMIT=192MB,
#    MULE_SESSION_SECRET, MULE_ACCESS_CODE_HASH, MULE_ORIGIN, MULE_ALLOWED_ORIGINS,
#    MULE_ALLOWED_HOSTS, COPILOT_PROVIDER=local, COPILOT_ALLOW_CLOUD_LLM=false).

# 5. Update frontend/vercel.json rewrite destination to your https://<service>.onrender.com/api/v1/:path*
#    Then deploy frontend on Vercel Hobby ($0/mo):
cd frontend
npm.cmd ci
npm.cmd run typecheck
npm.cmd run build
npx vercel login
npx vercel link
npx vercel --prod
```

*(Note: Once you confirm the live Vercel URL, update `MULE_ORIGIN` and `MULE_ALLOWED_ORIGINS` in Render to match it exactly, and verify whether Vercel's rewrite forwards the Render hostname or Vercel hostname in `MULE_ALLOWED_HOSTS`.)*
