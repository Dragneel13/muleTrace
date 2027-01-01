# Public guest release

The guest overlay applies to the isolated, sanitized Phase 9B source snapshot. The old access-code instructions in the Phase 9B report apply only to that earlier deployment. The guest application requires no code or judge credential. Keep the original snapshot, Windows offline release and provider state separate.

From the repository root, use a new suffix on every build. This release used v2.

~~~powershell
.venv\Scripts\python cloud/guest/build.py v2
.venv\Scripts\python -B cloud/guest/check.py .cloud-state/guest-v2/api -v
docker build -t muletrace:guest-v2 .cloud-state/guest-v2/api
~~~

The input is .cloud-state/phase9b, with the Railway-compatible Dockerfile, data attribution, original manifest and production rewrite. Do not use a live project directory containing provider state as input. Preserve that reviewed snapshot in secure backup. No training is required.

For local HTTPS testing, copy only the generated ui directory to a new .cloud-state/guest-browser directory. Use the npm lockfile to install and build there. Run cloud/guest/prepare_tests.py from the repository root. It copies the existing case and Copilot workflows, adds guest tests and points Chrome at a disposable Docker instance. Use the guest-v2 image tag above. Run the following from the browser directory.

~~~powershell
node node_modules/playwright/cli.js test
~~~

Only after authorized deployment, set LIVE_GUEST=1 in the test shell to use the real Vercel alias. This creates temporary synthetic cases, verifies the production TLS certificate and reloads the UI. Backend restarts are exercised locally only. Screenshots are written outside deployment folders. The browser fixtures require installed Chrome, Docker Desktop for local checks, Node and Git for Windows OpenSSL or the OPENSSL override.

The current linked Windows operator directories are %LOCALAPPDATA%\MuleTrace9B\guest-demo\api and ui. Do not upload this parent directory, the offline workspace, databases, tests or local credentials. Redeploy the reviewed api directory using railway up --service muletrace-api --environment production --detach. Verify readiness and a valid guest POST through the Vercel proxy. Then run vercel deploy --prod --scope dragneel13s-projects in ui. The native Railway service settings select Dockerfile, one worker, the existing persistent volume and serverless operation. Keep the exact frontend origin, API hostname, HTTPS proxy, secure cookies and signing secret. Leave Gemini disabled. No login route consumes an access-code hash in this release.

Guest identity is per cookie jar. Tabs in the same profile share it. Separate browser profiles are required on shared machines. The two-hour deadline is absolute. Export cases before reset or expiry. Cleanup runs at startup, new guest creation, reset and every ten minutes while running. Only records with guest actor prefixes lacking live guest sessions are removed. A sleeping service may defer expiry cleanup until wake. Pre-guest application records remain isolated.

The service limits guest creation to 30 per immediate peer and 60 globally per minute, with a maximum of 150 active guests. Proxy peers can be shared. Other limits include 120 reads and 30 writes per actor per minute, 180 aggregate guest writes per minute except reset, a 64 KiB request cap, 500 records or 4 MiB of JSON bodies per guest, and 49,152 SQLite pages per connection (192 MiB at 4 KiB pages). WAL, temporary files and indexes also require disk space. Exceeding quota rolls back the transaction. Rate counters are in memory and reset on restart. The shared demo is intended only for synthetic hackathon use. Avoid private data. Monitor volume and credits during heavy use. No paid fallback.

