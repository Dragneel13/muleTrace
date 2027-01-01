# MuleTrace AI · Phase 9B hosted verification

30 December 2026, Team JagteRaho. [Open the authenticated application](https://muletrace-jagteraho-567f.vercel.app). [Health](https://muletrace-api-production.up.railway.app/api/v1/health) and [proxied readiness](https://muletrace-jagteraho-567f.vercel.app/api/v1/readiness) are public. Analyst data requires a session.

## Deployed release

- Vercel Hobby project muletrace-jagteraho-567f, [production deployment](https://muletrace-jagteraho-567f-j4qjtjnjo-dragneel13s-projects.vercel.app). The same-origin HTTPS rewrite forwards API requests to muletrace-api-production.up.railway.app.
- [Railway service](https://railway.com/project/567f2cc3-14a4-45e6-aa14-21a7389ebfc3/service/d3f52d22-8efb-4498-aa08-0c088744208c) in production. Final deployment 2df9277b-138f-4831-ba39-1f2dbab1b93d succeeded. The 500 MB persistent volume is mounted at /srv/muletrace/state. The provider reports 48.78 MB occupied including filesystem overhead.
- Railway rejected the first local Dockerfile's build bind mount and VOLUME declaration. The release copy installs wheels under /install and uses a standard multi-stage COPY. The provider mounts persistent storage. The revised deployment succeeded, then saving native settings triggered the final successful rebuild. Only the isolated release copies were changed. The offline source, original database, Windows launchers, Git history and frozen model were left intact.
- The public GitHub deployment branch was inspected and was not used as the upload source. Its historical SQLite file at 9a7b7ed contained a single demo analyst and zero cases, sessions, notes, citations or other investigated table records. The branch tip 41ec9c3 removes that file. Scans found no live credential in the reviewed revisions or deployment files. Secret scans cannot guarantee absence. The unrelated key disclosed previously should be revoked.
- The allowlisted package excluded application databases, development credentials, full data and Git metadata. Railway verified 24 bundle assets on startup. The selected 67,384-row graph is incomplete. Full-history CTGI scores and original benchmark evaluation remain separate. The [data notice](https://muletrace-jagteraho-567f.vercel.app/SAML-D.txt) credits [Berkan Oztas](https://www.kaggle.com/datasets/berkanoztas/synthetic-transaction-monitoring-dataset-aml), describes modifications and carries [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The user confirmed noncommercial use. Keep the notice with adapted data.

## Hosted verification

**Final run passed both Playwright workflows in 2.6 minutes**, using Chrome, normal TLS validation, the production Vercel URL and a real Railway backend. No mocked service or local API. The first combined run had two test harness failures when a CLI command hung after restart. The harness switched to a bounded Railway API mutation. Both individual reruns and the final combined run passed. The logged 404 on transaction 0 was an intentional empty-state check. Earlier Phase 9A local tests are excluded.

| Workspace | Hosted evidence |
|---|---|
| Overview | Localized replay default, 67,384-row disclosure and loaded transactions |
| Risk Alerts | Pagination, filtering, exact IDs, transaction 2146, frozen TreeSHAP score 98.6439347 |
| Accounts | Sender 1009483043, priority, transactions and navigation |
| Network Explorer | Account expansion, directed edge selection and tooltip, split and merge across eight events |
| Money Trails | Forward and backward tracing, INR 13,000 reported, 12,000 attributable and terminal, 1,000 unresolved. 48,000 observed across hops is separate. |
| Cases | Two evidence items, note, decision and downloaded JSON verified after restart |
| Demo Replay | All five scenarios, cutoffs and playback. Circular transfer detected. Shared-device and payroll produced zero candidate groups. Payroll had 121 accounts and 120 events. |
| Model Evaluation | Context comparison and benchmark chart rendered |
| Data Management | Expandable catalogue, replay switch and no-match handling |

The local deterministic Copilot answered transaction, pattern and money-trail questions, reopened evidence after restart, required approval and retrieved the approved report after another restart. Gemini was disabled. Browser checks verified Secure, HttpOnly and SameSite=Lax on the session cookie, plus logout and reload. A separate 19-request hosted probe checked readiness, invalid login, anonymous rejection, bad origin, missing CSRF, two isolated analysts, cross-session read and write denial, SHAP, graph, tracing and revocation. Synthetic QA cases remain scoped to their test sessions.

Three final Railway shutdowns were followed by remounts and startup completion. At 10:42:06, 10:42:43 and 10:43:46 UTC the log intervals from shutdown to completed startup were approximately 4.99, 5.39 and 4.87 seconds. Initial container start to application startup completion was 3.16 seconds. Cold restart recovery was tested. A natural idle sleep cycle was not separately timed. [Serverless](https://docs.railway.com/deployments/serverless) is enabled. Allow for wake-up time and open the site before judging.

[Latency measurements](phase9b_latency.json) aggregate 122 completed API requests captured by Chrome during the final workflows. Median 282.7 ms, nearest-rank p95 545.7 ms and max 997.5 ms, excluding the separate restart polling loop. This includes intentional invalid input. Results depend on client location and are not a load test. Forty hosted screenshots are kept locally in .cloud-state/hosted-screenshots, including 768, 1366 and 1440 pixel widths and seven Copilot views.

## Cost and limits

At 10:45 UTC Railway's 30-minute telemetry showed 104.71 MB sampled maximum memory, 101.49 MB current and 0.0691 vCPU sampled peak. Samples may miss brief spikes. Railway reported $0.000315 of usage against $5 of included credit and $4.999685 remaining. Cash cost $0. No payment method, paid usage subscription or upgrade. Vercel reported Hobby.

The Railway API calls this workspace HOBBY during its introductory trial, with isTrialing true, 30 days remaining and isUsageSubscriber false. The current trial allows 1 GB and 2 vCPU. Under [Railway Free](https://docs.railway.com/pricing/free-plan) the subsequent limits are 0.5 GB RAM, 1 vCPU and one 0.5 GB volume. The ongoing free allowance is $5 per month subject to provider terms. Exhausting credit can suspend service. Check usage before judging and after transition. No paid fallback was authorized. Avoid uploading real data. There is one shared demo role and no high availability or cross-login recovery.

## Operations

Use Windows PowerShell on the signed-in machine, as the Windows user who performed setup. Do not commit credentials, provider links or the local operator directory. Separate copies of the sanitized source and deployment-specific changes are in the ignored .cloud-state/phase9b folder. The linked operator directories are under LOCALAPPDATA. The Vercel link created a local .env.local token file, excluded by the CLI's .env* ignore rule. Use only the linked subdirectories for the commands below. Keep the local offline application and deployment source separate.

### Judge access

The judge code is a random 128-bit credential protected by Windows DPAPI at %LOCALAPPDATA%\MuleTrace9B\judge.dpapi. Only its salted PBKDF2 hash went to the service. The session signing key is separate. Do not put either in a URL or send them in ordinary chat. Disable clipboard history and cloud sync before using the following on a private machine. Paste into the sign-in form or into a password manager to share by a private expiring link.

~~~powershell
$protected = Get-Content "$env:LOCALAPPDATA\MuleTrace9B\judge.dpapi" | ConvertTo-SecureString
Set-Clipboard -Value ([System.Net.NetworkCredential]::new('', $protected).Password)
Remove-Variable protected
~~~

After pasting, run `Set-Clipboard -Value 'cleared'`. If clipboard history was enabled, clear it too. Rotate the code after judging and rotate the signing secret to invalidate active cookies. The shared demo credential provides an isolated actor per login, not permanent named accounts. Each judge should use a separate browser profile. Keep the same session for the investigation. Export evidence before logout or the eight-hour expiry. A fresh login cannot retrieve a prior actor's cases.

### Restart and health

~~~powershell
$base = Join-Path $env:LOCALAPPDATA 'MuleTrace9B'
$bin = Join-Path $base 'node_modules\.bin'
$release = Join-Path $base 'release-9b'
Push-Location "$release\api"
$service = & "$bin\railway.cmd" service status --json | ConvertFrom-Json
if ($service.id -ne 'd3f52d22-8efb-4498-aa08-0c088744208c') { throw 'Wrong service' }
& "$bin\railway.cmd" api 'mutation($id:String!){deploymentRestart(id:$id)}' --raw-var "id=$($service.deploymentId)"
Pop-Location
Invoke-RestMethod https://muletrace-jagteraho-567f.vercel.app/api/v1/readiness
~~~

Wait for ready, cloud, subset true, graph and database true and CTGI. The API accepts the restart asynchronously. Check Railway logs for the volume mount and startup completion. Avoid restarting during a presentation.

### Redeploy

Use the same $bin and $release variables. Inspect all files first. The Railway directory must contain only the reviewed package, with no .env or databases. The deployment-only Dockerfile uses COPY from an install prefix and the Railway volume. The original Phase 9A Dockerfile would fail Railway validation. CLI uploads are independent of GitHub. Keep one service, one volume, port 8000, the exact frontend origin and the same secrets. Railway's legacy railway.json has a [2027-01-01 cutoff](https://docs.railway.com/infrastructure-as-code). The native service settings include the Dockerfile path, readiness endpoint, 60-second timeout, one replica, three retries on failure and sleep. Future deployments should rely on native settings and verify Dockerfile detection in build logs.

~~~powershell
Push-Location "$release\api"
& "$bin\railway.cmd" status
& "$bin\railway.cmd" up --project 567f2cc3-14a4-45e6-aa14-21a7389ebfc3 --service muletrace-api --environment production --detach
Pop-Location
# Confirm backend success and readiness before deploying the UI.
Push-Location "$release\ui"
& "$bin\vercel.cmd" deploy --prod --scope dragneel13s-projects
Pop-Location
~~~

### Rollback after a future update

Only use a retained compatible deployment. These commands are recovery instructions and were not executed. Vercel Hobby may allow only the immediately preceding production deployment. The earlier Railway release is marked removed and the original Vercel release has no earlier production version. If a target is unavailable, redeploy the retained local source from this release. An application rollback does not restore SQLite. Before schema changes obtain a verified database backup following [the backup procedure](../docs/phase9a_operations.md#recovery). The account has no automated volume backup allowance. Never detach or delete the only state volume during recovery.

~~~powershell
Push-Location "$release\api"
& "$bin\railway.cmd" deployment list
& "$bin\railway.cmd" api 'mutation($id:String!){deploymentRollback(id:$id)}' --raw-var id=2df9277b-138f-4831-ba39-1f2dbab1b93d
Pop-Location
Push-Location "$release\ui"
& "$bin\vercel.cmd" rollback https://muletrace-jagteraho-567f-j4qjtjnjo-dragneel13s-projects.vercel.app --scope dragneel13s-projects
Pop-Location
~~~

