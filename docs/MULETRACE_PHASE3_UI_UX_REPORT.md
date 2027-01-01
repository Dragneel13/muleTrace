# MuleTrace AI · Phase 3 UI and guided investigation

Local-only changes on main over 2e63ba35f81a41ea8b5a03841aa75a3f81932779. The starting tree already included the guest release and the first two improvement phases. See `.cloud-state/p3/status.txt` and the verified 248-file `before.zip` including the 22 Phase 2 checkpoint files. Paths below are relative to `.cloud-state/p3` unless otherwise stated. No publication, live provider, new framework, backend or scoring changes.

## Judge walkthrough

Allow about 30 seconds to describe the synthetic complaint, 40 to read the outgoing arrows, 40 to reconcile the trace, 40 to review the cited explanation and 30 to save and export. This is a suggested speaking schedule. Automated elapsed times are reported separately.

1. Choose **Start Guided Investigation** from Overview. Reveal the later transfers following the simulated ₹9,000 complaint. This fixture supports graph findings only.
2. Inspect the detected network. Read direction from sender to recipient and inspect the transaction list. A split is a lead, never proof of guilt.
3. Trace the original payment. Distinguish the one-time principal from repeated movement. Review terminal paths, missing balances and scope limits.
4. Open Copilot, select **What amount remains unresolved?** and review the references. Close it, choose **Save to case** and review the editable reason before confirming.
5. Review the snapshot and export the JSON before guest expiry. Exit to Overview. Independent exploration, other scenarios and existing deep links remain available.

## Acceptance ledger

|ID and initial problem|Status|Implementation and reproduction|Expected and observed outcome|Residual risk|
|---|---|---|---|---|
|P3.1 · Existing entry exposed filters before purpose. The complaint was buried, narrow tables hid fields and account context preceded the priority explanation.|VERIFIED|Baseline local guest release, workspace, guest and both Phase 2 Playwright tests. See before/visitor.png, before/1366/{overview,alerts,accounts,network,trails,cases,demo}.png and before/impact.png.|4 passed in 2.1 minutes, base.log. Kept bundled Inter, Recharts, Cytoscape, navigation and direct routes.|No live-site comparison.|
|P3.2 · Manual scenario handoffs|VERIFIED|main.tsx Shell, components/Guide.tsx Guide, guest App and build overlay. Judge 1366 and 390, Keyboard test.|Two entry choices plus more scenarios, five stages, progress, back, exit and explained restart. Existing session APIs, graph, trace, Copilot and JSON used without manual identifiers.|Restart opens a new replay subject to guest quotas.|
|P3.3 · Priority below fold and hidden fields|VERIFIED|pages/Monitor.tsx Overview, components/Activity.tsx and shared.tsx Table/Events. Judge 1366, Phase 1 spike fixture and isolated records fixture.|Queue and chart start visible together. Sortable activity data, full peak, narrower dates, secondary transfer detail, review tier separate from CTGI score. Long references, multiline reason, unavailable amount, ₹1,23,45,678.90 and empty query tested.|Sort arrows sort visible rows. Server filters and sort govern paging. The full trend extends below the fold.|
|P3.4 · Hard to compare periods and follow allocations|VERIFIED|Monitor Accounts, features/Canvas.tsx, Controls.tsx and pages/Trails.tsx. Workspace, Phase 1 and Phase 2 trace, Judge tests.|Identity and priority precede section navigation. Period values pair by unit and stack on mobile. Comparison and evidence shortcuts focus existing controls. Graph has a selection fit, legend and transaction list. Persistent form labels, positive-denominator coverage and per-lot stop descriptions preserve observed volume and principal accounting.|In-page section links keep all content reachable instead of hiding sections behind exclusive tabs. Stop descriptions only explain the bounded FIFO search.|
|P3.5 · Losing drafts and confusing projections with evaluation|VERIFIED|shared Action, Cases.tsx, CopilotPanel, Intelligence EvidencePanel/Simulator. Judge journeys open a trace and return to the draft, Phase 2 references and impact, staffing reset.|Snapshot count, case reference and analyst decision appear separately. Notes survive in-app navigation. Assumptions grouped by projection and staffing, frozen results identified separately. Unsupported thresholds remain unavailable.|Drafts are in-memory only. Synthetic resemblance does not establish a business identity.|
|P3.6 · Slow requests, keyboard and failures|PARTIAL|Guest App, Shell, shared Wait/Save and styles/app.css. Keyboard, Slow records and Additional startup checks.|Retry and input preservation checks use injected failures followed by real responses. Tab to guide, Enter, Escape and restored modal focus tested. Reduced-motion preference enabled.|Representative faults and empty states tested. No exhaustive empty/partial/error matrix for every endpoint, assistive technology audit or formal accessibility certification.|
|P3.7 · Missing mobile journey and timing|VERIFIED|cloud/guest/phase3.spec.ts, local Chrome over HTTPS. See viewport evidence below.|Both guided exports parsed, chart/table and graph reachable, no page-wide overflow or unexpected console errors in final Judge runs.|Browser automation measures interactions, not human comprehension. CSS zoom covers content reflow, not browser chrome.|

## Viewports and evidence

Each Judge check waits for guest entry, verifies the primary action in view, checks document overflow at each capture, opens the graph, inspects the filtered benchmark alert and changes staffing to zero. 1366×768 and 390×844 cover the complete complaint path. 1440×768, 1280×768, 1024×768 and 768×768 use the independent split-and-merge network. Compare `before/1366/overview.png` with `after/1366/entry.png`. See `after/<width>/{entry,network,alerts,impact}.png`, plus trace, answer and export for the two full journeys and `after/zoom.png` for 200% CSS zoom. The 390 px view wraps search and retains the Guest Demo indicator. Dense records scroll within their regions. Existing full workspace captures are in guest-shots. Before images are from the approved release, with no matching 390 px baseline.

Contrast computed from sRGB against white for primary text 14.85, muted text 7.13, forest 12.04, action 6.42, activity green 5.48 and red 5.04 to one. None below 4.5 among these pairs. Other states, platform font rendering and all chart combinations were not individually measured.

## Build and recovery

The old entry bundled chart and workspace code at 860.99 kB. Shell now defers Copilot, cases, trails and validation alongside the existing network split. Activity loads the chart library separately. Final guest entry 359.59 kB (115.29 gzip), shared Cartesian chart 409.22 kB and largest Explore chunk 471.92 kB. No raised warning threshold. Overview still requests the chart chunk. These are bundle sizes, not network latency estimates.

Early runs exposed a development-only React import order error, a text locator that clicked export instructions, a port collision during a concurrent retry, a missing test-stage package manifest, an unfiltered alerts page that did not contain 2146 and a missing browser icon. The initial offline run passed one of three. An intermediate guest run passed the seven existing tests and failed the six new viewport checks. Corrected import order, role-based link selection, isolated staging, explicit transaction filter and inline SVG icon. Type and formatting checks also caught incomplete JSX during editing. Preliminary logs include offline.log, guest.log, retry.log, all.log and aux.log. No skipped, failed or duplicate runs included in final counts.

## Final checks and reproducibility

Run in PowerShell from the repository root, using the existing Python environment, locked frontend modules, sanitized source snapshot and Docker Desktop. Leave LIVE_GUEST and GEMINI_API_KEY empty and set COPILOT_PROVIDER to local. Test runs used fresh local databases and temporary HTTPS origins. The browser package was copied from the generated guest UI with a local junction to the existing locked guest node_modules. Reuse the same Docker build when only the UI changed. Never point the tests at a public application.

|Check and command|Observed result|Exit|Log|
|---|---|---|---|
|.venv/Scripts/python -m unittest discover -s tests|24 passed in 77.433 s|0|tests.log|
|.venv/Scripts/python -m unittest discover -s backend/tests|43 passed in 55.019 s|0|backend_tests.log|
|.venv/Scripts/python cloud/guest/build.py p3qa|24 synthetic bundle files verified, 13,284,028 bytes|0|generated sibling guest-p3qa|
|docker build -t muletrace:p3 .cloud-state/guest-p3/api|Local runtime image built|0|docker.log|
|.venv/Scripts/python -B cloud/guest/check.py .cloud-state/guest-p3/api -v|5 passed in 0.846 s|0|check.log|
|frontend · npm.cmd run typecheck|Application and test TypeScript passed|0|qa-types.log|
|frontend · npm.cmd run build -- --outDir ../.cloud-state/p3/qa-offline-dist|Built separately in 13.15 s Vite time|0|qa-offlinebuild.log|
|frontend · npm.cmd test|3 passed in 2.5 min. Includes development server and launcher smoke test using existing offline dist.|0|qa-offline.log|
|qa · npm.cmd run build|Guest production bundle, 23.14 s Vite time|0|qabuild.log|
|regression · node node_modules/playwright/cli.js test copilot.spec.ts guest.spec.ts phase1.spec.ts phase2.spec.ts workspace.spec.ts|7 passed in 3.8 min|0|regression.log|
|qa · node node_modules/playwright/cli.js test phase3.spec.ts|9 passed in 1.6 min before two further checks added|0|qa.log|
|fault · node node_modules/playwright/cli.js test phase3.spec.ts -g "Additional startup"|1 passed in 36.0 s|0|fault.log|
|fault · node node_modules/playwright/cli.js test phase3.spec.ts -g "Bounded and empty"|1 passed in 26.2s|0|bounded.log|
|git diff --check -- frontend/src frontend/index.html|Clean, Windows line-ending notices|0|local console|

Reproduce all browser tests sequentially in a fresh copy of the generated UI at .cloud-state/p3/browser. Generate the test harness with `.venv/Scripts/python cloud/guest/prepare_tests.py p3` from the root, then run `npm.cmd run build` and `node node_modules/playwright/cli.js test` from that copy with node_modules available. The builder protects existing output, so choose a fresh package suffix for a rebuild. The measured runs isolated the same bundle on HTTPS ports 15178, 15179 and 15180 with API ports 18128, 18129 and 18130 respectively, replacing the standard local port pair in the generated harness only. Test-only request interception was limited to failure and boundary conditions. The complete guide used the actual API.

|From usable entry, seconds|Network|Cited answer|Parsed download|
|---|---:|---:|---:|
|1366×768|1.243|3.400|4.338|
|390×844|0.899|2.777|3.646|

Zero IDs entered. Includes screenshot waits and requests through local HTTPS. Network through trace and cited answer took the longest segment. Startup is separate. Local Docker used 512 MiB memory and memory-plus-swap, 0.5 CPU. Across final guest checks, readiness took 8.681–13.783 s. Maximum server VmHWM was 189,488 KiB (185.0 MiB), maximum reported cgroup memory.peak 136,974,336 bytes (130.6 MiB). These counters account for memory differently. No OOM events or kills recorded. All 91 API package files matched by SHA-256 between image input and final stage. This verifies local scripted load only.

## Files and reversal

- cloud/guest/App.tsx
- cloud/guest/build.py
- cloud/guest/phase3.spec.ts
- cloud/guest/prepare_tests.py
- docs/MULETRACE_PHASE3_UI_UX_REPORT.md
- frontend/index.html
- frontend/src/components/Activity.tsx
- frontend/src/components/CopilotPanel.tsx
- frontend/src/components/Guide.tsx
- frontend/src/components/Intelligence.tsx
- frontend/src/components/shared.tsx
- frontend/src/features/Canvas.tsx
- frontend/src/features/Controls.tsx
- frontend/src/main.tsx
- frontend/src/pages/Cases.tsx
- frontend/src/pages/Monitor.tsx
- frontend/src/pages/Trails.tsx
- frontend/src/styles/app.css

No change to guest permissions, models, evaluation records, trace math, storage or the separate offline production bundle. Future release would require rebuilding the guest UI and serving all hashed route chunks together. No migration. The old live application remains untouched. To reverse, compare against before.zip in a separate directory and selectively restore Phase 3 edits only. Preserve subsequent work and remove only the newly added Phase 3 files if reverting. The checked local delta is phase3-local.zip. No commits or deployment.

**93 passing executions** across the final checks, including the prior 82 and 11 new browser tests. The additional empty-state test initially expected a high minimum to remove every transfer. The engine retains the reported seed. The corrected test requires the original ₹12,000 transfer and checks that no downstream split events remain. See partial.log and bounded.log. Empty dashboard, alert, account, case and scenario states and graph-only coverage were exercised. Recommend a local judge rehearsal and manual accessibility review before release approval. Hold production and Phase 4.