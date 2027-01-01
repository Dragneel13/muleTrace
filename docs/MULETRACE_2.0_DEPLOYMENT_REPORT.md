# MuleTrace AI 2.0 deployment report

## Release decision

**CONDITIONAL** for public hackathon demonstration. The existing [submission URL](https://muletrace-jagteraho-567f.vercel.app) now serves the 2.0 release. Nine hosted browser tests passed. A restart preserved the test case and evidence. The first automated readiness polling attempt timed out and subsequent checks returned HTTP 200. Exact recovery time remains unverified. Remaining Railway credits were unavailable in the CLI usage response. Confirm the allowance before extending the demo period.

## Versions and backup

The frontend deployment is `dpl_HburSFRKU7rSmvhtSSUAHSFHLKAE` in the existing Vercel project. Railway deployment `e6ba7b14-a168-4ef8-bc28-17f743cbf1ce` reports SUCCESS. Its image digest is `sha256:311f0f6d1ea44898c713645f3074488bd0b5a116754e93cd8b7c47929d993e08`. The source is the working tree based on Git revision `2e63ba35f81a41ea8b5a03841aa75a3f81932779`. The local release checkpoint is `.cloud-state/p4/release.zip`. No new Git commit was created.

The previous Vercel deployment was `dpl_2zRUJVFyCmUDwNv7vjV1cY2X6E1z`. The previous Railway deployment was `9e8e816f-ba3c-4be0-b9ae-268bafd0a697` with image digest `sha256:bebae03480d26d28e497a335d80d7cd15f30c056ad41ade70424143ecd2491ff`. Railway now lists it as removed, so availability of a dashboard rollback depends on retention.

A consistent SQLite backup was created with the SQLite backup API on the existing volume at `/srv/muletrace/state/phase5-predeploy-backup.sqlite`. Its downloaded copy at `.cloud-state/p4/verified-predeploy.sqlite` passed integrity_check and contains private case state. Keep it restricted. The new application opened a copy of that database and returned 200 for readiness, guest creation and cases. Temporary SSH keys used for backup were revoked and removed locally.

## Hosted verification

Fresh Chrome contexts opened the public alias without a code. The browser suite passed 9 tests in 3.4 minutes. It covered the guided path, all nine workspaces, account comparison, evidence, grouped alerts, simulator changes, Copilot citations, draft approval and export. Desktop, tablet and mobile checks used 1366, 768 and 390 pixel widths, with additional workspace captures at 1440. Guest tests checked cookie flags, CSRF rejection, independent sessions, reset and cross guest access. A separate export attempt from another guest returned 404. After the real Railway restart the same authorized case export returned one evidence snapshot and its trace still reported 1,000 unresolved.

|Numerical check|Observed|
|---|---|
|Transaction 2146|98.6439347 / 100|
|Split and merge|7 accounts, 8 events|
|Reported principal|₹13,000|
|Potentially attributable|₹12,000|
|Unresolved|₹1,000|
|Observed volume|₹48,000|
|Payroll|121 accounts, 120 events, 0 candidate groups|
|Shared device control|0 candidate groups|
|Frozen CTGI test precision|99.8777%|
|Frozen CTGI test recall|99.5125%|

The last two figures are held out synthetic benchmark results independently reproduced in Phase 4. The hosted evaluation displays the frozen results. Scores are transaction risk signals. Localized amounts and channels are simulated. Graph coverage is incomplete and confirmed mule account labels are unavailable.

## Performance

Requests through the public Vercel proxy used one fresh guest and six sequential requests per route. The first request is listed separately. P95 uses nearest rank across five warm requests and is therefore the maximum observed warm value.

|Route|First ms|Warm median ms|Warm P95 ms|
|---|---:|---:|---:|
|Dashboard replay|345.02|330.98|370.82|
|Transaction 2146|327.29|342.83|368.66|
|Impact simulator|274.89|287.08|344.31|

Three concurrent fresh browser contexts reached the usable guide in 1,118, 1,140 and 2,119 ms. Their DOM ready times were 216, 232 and 1,217 ms. This small sample does not establish capacity under sustained load.

Railway reported a one hour maximum of 0.1032 vCPU and 207.96 MB memory, with 148.38 MB average memory. The existing service limit was 2 vCPU and approximately 1,024 MB. Volume usage was 55.07 MB of 500 MB, with a 58.38 MB maximum in that window. These are provider aggregates.

The restart command returned success after 57.28 seconds. The first polling script reached its 150 second deadline. Subsequent direct and proxied health and readiness checks returned 200. Exact time to recovery could not be established. Persistent evidence was verified afterward.

The local performance probe was rerun with strict temporary directory cleanup and exited successfully. Dashboard, account and transaction warm medians were 6.52, 62.06 and 124.76 ms respectively in the local test client.

## Cost

No subscription or resource upgrade was purchased. Railway reported current usage of $0.03445 and estimated period usage of $0.04829 at the time of inspection. The usage response supplied no remaining credit balance or configured usage limit. This estimate is not a guarantee of zero future charges. Vercel used the existing Hobby project. Check the billing dashboard for remaining allowance and applicable limits before prolonged use.

## Screenshots

Hosted captures from the fresh browser sessions

- [Overview](../.cloud-state/p5/guest-shots/1440/overview.png)
- [Risk Alerts](../.cloud-state/p5/guest-shots/1440/alerts.png)
- [Network Explorer](../.cloud-state/p5/guest-shots/1440/network.png)
- [Money Trails](../.cloud-state/p5/guest-shots/1440/trails.png)
- [Accounts](../.cloud-state/p5/guest-shots/1440/accounts.png)
- [Cases](../.cloud-state/p5/guest-shots/1440/cases.png)
- [Demo Replay](../.cloud-state/p5/guest-shots/1440/demo.png)
- [Model Evaluation](../.cloud-state/p5/guest-shots/1440/evaluation.png)
- [Data Management](../.cloud-state/p5/guest-shots/1440/data.png)
- [Comparison](../.cloud-state/p5/guest-shots/comparison.png)
- [Evidence](../.cloud-state/p5/guest-shots/evidence.png)
- [Impact simulator](../.cloud-state/p5/after/1366/impact.png)
- [Mobile guide](../.cloud-state/p5/after/390/entry.png)

## Rollback

Use the Vercel dashboard to promote the previous ready deployment or run the following with the existing account.

~~~powershell
vercel rollback https://muletrace-jagteraho-567f-kgs7peuuy-dragneel13s-projects.vercel.app --scope dragneel13s-projects
~~~

In Railway open the existing service Deployments tab and use the previous successful deployment’s rollback action if retention permits. The previous deployment is listed as removed. If unavailable, redeploy the reviewed prior backend package or retained image to the same service. Verify the digest and environment before switching. Keep the existing volume and secret configuration. Never restore over the active database.

If a database restore is necessary, stop writes, verify the private backup using `cloud/backup_restore.py verify --backup PATH`, and restore to a new filename. Point MULE_DB at that file and restart the compatible service. Verify readiness, guest isolation and case export before reopening. The backup and local migration were tested. A live rollback was not performed.

## Judge walkthrough

Open the submission URL in a fresh browser. Choose Start Guided Investigation, reveal the complaint transfers and inspect the network. Trace the original payment, open Copilot and inspect its cited answer. Save to a case and export the evidence. For the ₹13,000 example choose the split and merge replay. Use Model Evaluation to show the synthetic benchmark and adjust the staffing assumptions. Export before guest reset or expiry.

The walkthrough is intended for three minutes of narration. Local offline launchers remain available if the host sleeps or connectivity fails. The live provider was kept in local Copilot mode and no paid AI API was enabled.

## Evidence and limits

Local logs and screenshots are in `.cloud-state/p5`. The browser run used actual hosted services, with targeted intercepted requests only in the existing error recovery tests. No sustained load test, formal accessibility certification, or live rollback was performed. Hosting account limits and remaining credits require dashboard confirmation.
