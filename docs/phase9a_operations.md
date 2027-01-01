# Phase 9A operator guide

**Local preparation only. No provider deployment is authorized.** Keep the Windows launchers unchanged. Do not source cloud variables in the offline shell. The original full ledger stays local. See [verification](../reports/phase9a_verification.md).

## Cost and capacity decision

Prices in USD before taxes, additional traffic, seats and backups. Confirm the quote and permitted use at approval. No account billing was examined.

| Option | CPU and RAM | Storage and availability | Estimated backend bill |
|---|---|---|---|
| [Railway Free](https://docs.railway.com/pricing/free-plan) | 1 vCPU, 0.5 GB maximum | One 0.5 GB volume. Sleeps after 5–10 min without outbound activity. First request pays wake latency. Service stops if credit is exhausted. | $0 within $5 monthly usage. A new account starts with a different 30-day trial. |
| [Railway Hobby](https://docs.railway.com/pricing/plans) | Plan ceiling 48 vCPU and 48 GB per service. Start with a 1 vCPU and 1 GB limit for headroom where configurable. | Up to 5 GB per volume. One replica, serverless off. | $5 minimum including usage. About $5 at light usage, $7.20 for the heavier example below. |
| [Render Free](https://render.com/docs/free) | 0.1 CPU and 512 MB | No persistent disk. Sleeps after 15 idle minutes, wake can take about a minute. State can disappear. | $0, unsuitable for durable cases. |
| [Render paid compute](https://render.com/docs/compute-plans) | 0.5 CPU and 512 MB or 1 CPU and 2 GB | One [persistent disk](https://render.com/docs/disks) at the state path. No idle sleep. | [Compute and disk pricing](https://render.com/pricing) gives $7 + $0.25 for 1 GB or $25 + $0.25, before overages. |

[Railway rates](https://docs.railway.com/pricing) give $10 per average GB-month RAM, $20 per average vCPU-month, $0.15 per GB-month volume and $0.05 per GB egress. A modelled 0.30 GB, 0.03 vCPU, 1 GB volume usage and 1 GB egress costs $3.80 usage, billed at the $5 Hobby minimum. At 0.50 GB and 0.10 vCPU it is $7.20. With Free's 0.5 GB volume and the first workload the estimate is $3.725 before sleep. These averages are planning assumptions. Peak RSS does not establish billing averages. Configure spend notifications and watch usage. [Volumes](https://docs.railway.com/volumes) require downtime on redeploy. A single SQLite writer service is appropriate for a small synthetic demo with occasional interruptions.

Choose Railway Free for rehearsals. Choose Hobby for a scheduled demo requiring a warm service. Render paid is a predictable alternative. The legacy cloud/render.yaml is an optional **ephemeral** sandbox only. It requires a repo with the staged files, which main does not contain. Keep the analytical files in the image. Attach only the state volume. A separate DB or bucket is unnecessary for serving. Retain an encrypted backup off the volume.

[Vercel Hobby](https://vercel.com/docs/plans/hobby) is $0 only if this use qualifies as personal and non-commercial. Verify the team's eligibility and collaboration needs. Otherwise [Vercel Pro](https://vercel.com/pricing) starts at $20/month plus usage and seats. Estimated warm total $5/month on eligible Hobby frontend or from $25/month with one paid frontend seat. No Gemini, bank API, external financial data or managed PostgreSQL required.

## Approved operator sequence

Only after approval for data distribution, spend and exposure. Use authorized Railway and Vercel accounts with MFA, CLI access, a password manager and an encrypted backup destination. Review the already published Git history and synthetic data license first. Rotate the previously disclosed provider key even though this profile uses no provider. Do not reuse secrets.

1. Reserve a dedicated Vercel project and its stable HTTPS hostname. Create an empty Railway service named muletrace-api in a dedicated staging environment, Dockerfile builder, one replica. Provision its generated HTTPS hostname with internal target 8000. Route only through the trusted provider TLS edge, which must overwrite forwarded protocol headers. Disable public TCP forwarding. Attach a persistent volume at `/srv/muletrace/state`. Set the service health path to `/api/v1/readiness`. For staging, protect Vercel previews and restrict operator access where available.
2. Generate fresh credentials locally in a private terminal. Send them only to the provider secret store. Use a high-entropy code with at least 20 random characters and distribute it privately. Never put credentials into a browser build, command argument, Git file, log or chat.

~~~powershell
.venv\Scripts\python cloud/hash_password.py
.venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(48))"
~~~

3. Apply [the complete template](../cloud/.env.production.example) in the backend service only. Set MULE_SESSION_SECRET to the second result and MULE_ACCESS_CODE_HASH to the first, retaining all literal dollar signs. Leave MULE_ACCESS_CODE unset. Use MULE_ORIGIN and MULE_ALLOWED_ORIGINS equal to the exact HTTPS frontend origin with no trailing slash, MULE_ALLOWED_HOSTS equal to the exact backend hostname without scheme. Keep MULE_TRUST_PROXY=true only behind the TLS edge. Keep MULE_MODE=cloud, MULE_FORCE_HTTPS=true, MULE_COOKIE_SECURE=true, MULE_COOKIE_SAMESITE=lax, MULE_DB=/srv/muletrace/state/cloud.sqlite, MULE_EPHEMERAL_STORAGE=false, MULE_SUBSET_MANIFEST=/app/subset.json, COPILOT_PROVIDER=local, COPILOT_ALLOW_CLOUD_LLM=false. Leave all GEMINI_* unset. Use PORT=8000 or match Railway's injected port. No frontend environment variables. Leave VITE_API_BASE unset. Use an agreed stable origin for the Vercel staging project. The [external rewrite](https://vercel.com/docs/rewrites) proxies /api/v1 through that origin.

4. Run from repo root. Replace values with approved IDs and the real DNS hostname. Use a fresh staging name each time. Never upload the repository, the demo branch, .cloud-state as a whole, or the local QA folders. The template frontend/vercel.json intentionally points to an invalid host. The staging command produces the actionable file. Inspect the two staged directories and the rewrite manually before uploading. Copy only these new directories outside the Git tree to avoid inherited ignore rules.

~~~powershell
$apiHost = Read-Host 'Approved backend hostname'
$project = Read-Host 'Approved Railway project ID'
$release = 'release-' + (Get-Date -Format yyyyMMddHHmmss)
.venv\Scripts\python cloud/verify_bundle.py
if ($LASTEXITCODE) { throw 'Invalid bundle' }
.venv\Scripts\python cloud/stage.py $apiHost --name $release
if ($LASTEXITCODE) { throw 'Staging failed' }
$stage = Join-Path $env:TEMP $release
if (Test-Path $stage) { throw 'Select a fresh directory' }
Copy-Item -LiteralPath ".cloud-state/$release" -Destination $stage -Recurse -Force
Get-ChildItem $stage -Recurse -Force -File | Select-Object FullName,Length
docker build -t muletrace:9a "$stage/api"
if ($LASTEXITCODE) { throw 'Build failed' }
~~~

5. After reviewing contents and credentials, [deploy the backend](https://docs.railway.com/cli/up) to the selected project. Verify the mount and non-root write access before using real session cookies. Ensure the ingress preserves secure cookies and refuses direct plaintext access.

~~~powershell
railway login
Push-Location "$stage/api"
railway up --project $project --environment staging --service muletrace-api
Pop-Location
Invoke-RestMethod "https://$apiHost/api/v1/readiness"
curl.exe -i "https://$apiHost/api/v1/cases"
~~~

Require ready, mode cloud, subset true, then 401 for cases. Stop on any mismatch. Check origin rejection and missing CSRF. The shared code grants one isolated demo role only. Tokens expire after eight hours by default. Logout and subsequent login allocate different actors. Cases survive restart for the same live cookie and secret. There is no cross-login recovery, named-user directory or bank-grade identity service. The in-memory limiter resets on restart and groups sign-ins by immediate proxy peer, so shared proxies may throttle several judges together. Configure provider edge limits too. Do not ingest real case material.

6. [Deploy the frontend](https://vercel.com/docs/cli/deploy) to the approved dedicated staging project. During link select that existing project and the current directory. The production alias below belongs only to that staging project. Check the target before executing.

~~~powershell
vercel login
Push-Location "$stage/ui"
vercel link
vercel deploy --prod
Pop-Location
~~~

Verify no cached personalized responses, exact origin, no Set-Cookie stripping, 401 before login, valid and invalid login, two independent analysts, all five scenarios, transaction 2146 explanation, evidence retrieval after restart, backup and recovery, storage and billing. Confirm HTTPS on both hosts. Keep the offline launchers ready. Live provider verification and broader publication need authorization.

## Recovery

Back up before any migration. Run in the service shell as UID 10001 with private permissions. Transfer the verified SQLite and matching JSON together to encrypted storage with access restricted to operators. Keep seven daily copies and a pre-release copy. Check free space and retention regularly. Treat both the database and volume snapshots as sensitive.

~~~sh
umask 077
cd /app
state=/srv/muletrace/state
python cloud/backup_restore.py backup --db "$MULE_DB" --out-dir "$state/backups"
# Supply the exact returned backup path
read -r backup
python cloud/backup_restore.py verify --backup "$backup"
python cloud/backup_restore.py restore --backup "$backup" --db "$state/recovered.sqlite"
~~~

Stop writes before cutover. Use an unused recovery filename. Leave the current DB, WAL and SHM intact. In maintenance mode point MULE_DB to the verified recovered file and redeploy the compatible previous image and frontend revision. Restore the matching manifest and signing secret for session continuity only if uncompromised. After a security incident rotate secrets and invalidate all sessions. A restored DB can otherwise revive previously revoked tokens. Verify readiness and scoped evidence before reopening. Roll back a failed cutover by reverting MULE_DB to the intact prior path and selecting the previous deployment. The local tests cover logical backup, integrity and restore. Provider snapshots, failover and cutover remain untested.

