# MuleTrace AI 2.0 release verification

The existing [public submission URL](https://muletrace-jagteraho-567f.vercel.app) serves the updated release. Source revision `8d55d8faaaa8b591d90d88c91de281e15c8d1d1f` was pushed to `main`. The frontend deployment is `dpl_5pK59NYkRMusiMzi6KwQYXEB9KRt` and the Railway deployment is `88141c17-8927-4c23-ac25-c4cfa42cbcd0`.

## Verification

The final local backend suite passed 48 tests, including the two startup-backup tests, and the core suite passed 28. Five guest security tests, four local browser tests, 15 cloud-profile browser tests and nine local audit checks passed. TypeScript checks, Vite builds and the Docker build passed. An isolated container verified backup creation and readiness with production security settings. The initial smoke test omitted required security settings and failed; the corrected test passed.

All 15 browser tests passed against the public URL in 4.0 minutes. They cover guest isolation, guided journeys, responsive layouts, the nine workspaces and case export. Hosted screenshots are in [screenshots/hosted-2.0](screenshots/hosted-2.0/). A deliberately invalid transaction lookup produced an expected 404 during the suite.

Live API checks returned CTGI score 98.6439347 for transaction 2146 and an explanation with increasing and decreasing factors. Split-and-merge returned seven accounts and eight events. Reported principal was ₹13,000, attributable and terminal principal ₹12,000, unresolved ₹1,000 and observed transfer volume ₹48,000. Payroll returned 121 accounts, 120 events and zero candidate groups. Shared-device returned zero candidate groups. The reported-scam and circular fixtures each returned one candidate group in the tested bounded graphs.

The frozen held-out CTGI precision and recall remain 99.8777% and 99.5125% from the original synthetic benchmark. These are not real-world banking results. The cloud subset has incomplete graph coverage and uses original full-history frozen scores.

An isolated synthetic case with a note and evidence remained exportable after a controlled Railway restart. The first restart probe hung in its local CLI wrapper; a separate staged probe verified persistence. Exact restart recovery time was not established.

Five requests per route through the public proxy gave the following small-sample timings. P95 uses nearest rank.

| Route | Median ms | P95 ms |
| --- | ---: | ---: |
| Replay dashboard | 294.4 | 321.6 |
| Transaction 2146 | 345.0 | 382.4 |
| Impact simulator | 284.8 | 300.0 |

Railway's one-hour aggregate reported 364.4 MB maximum memory, 78.1 MB average memory and 0.1481 vCPU maximum. The window can include activity outside this release. These measurements do not establish sustained capacity.

## Backup and rollback

Direct volume download failed to initialize SFTP. The cloud entrypoint instead creates a verified online SQLite backup on the existing persistent volume before application startup and migrations. The hosted startup log confirmed its integrity check and SHA-256 marker. This is a volume-local backup, created during deployment startup, and is not an independent off-volume copy. Keep an authorized off-volume backup when the provider's file interface is available.

For frontend rollback, run `vercel rollback dpl_HburSFRKU7rSmvhtSSUAHSFHLKAE --scope dragneel13s-projects`. For backend rollback, use the retained deployment in the Railway dashboard if available, or rebuild the sanitized release from the prior source revision with the existing project and service. Verify readiness and guest access afterward. Preserve the volume. Restore SQLite only with the application stopped and a verified backup, using `cloud/backup_restore.py`.

## Hosting and limitations

No subscription or upgrade was purchased. Railway reported current usage of approximately $0.0396 and estimated period usage of $0.0428. The CLI did not report a remaining credit balance or usage limit. These figures do not guarantee zero charges. Vercel used the existing Hobby project. Confirm billing allowance before prolonged use. The deployment uses local Copilot and keeps external AI disabled.
