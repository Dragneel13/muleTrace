# MuleTrace AI · Final submission readiness

## 1. Executive summary

**HOLD for the updated public submission.** The local candidate builds and
its principal workflows have been exercised. The existing public URL has not
been updated or reverified in this work. No push or deployment was performed.
Baseline revision b1414545694ff774c8b2cad392eb9d02611737de on main.
The candidate is an uncommitted working-tree change. Frozen models and
thresholds remain unchanged.

## 2. Feature inventory

| Feature and location | Purpose and service | Verification | Limitations |
|---|---|---|---|
| Overview | Dashboard and queue over active ledger | Browser workspace suite | Counts reflect selected coverage |
| Risk Alerts | Search and review frozen transaction scores | Browser and API suites | Scores are not account labels |
| Network Explorer | Directed bounded graph engine | Browser and graph suites | Candidate groups are heuristic |
| Money Trails | FIFO principal allocation | Financial tests and local audit | Opening balances unknown |
| Accounts | History and synthetic reference comparison | Browser and comparison tests | References cannot verify purpose |
| Cases | Scoped SQLite snapshots, notes, decisions and exports | API, browser and PDF checks | Guest records expire |
| Demo Replay | Cutoff-based synthetic timeline | Browser and guest suites | Synthetic scenario timing |
| Model Evaluation | Frozen metrics and workload projections | API, browser and independent fixture | No institutional validation |
| Data Management | Catalogue and provenance | Browser and bundle verification | Cloud coverage incomplete |
| Copilot | Local scoped evidence and analyst approval | Browser Copilot workflow | Local rule-based fallback |
| Guided journeys | Navigate existing workspaces with context | Browser journey tests | Human duration unmeasured |
| PDF | ReportLab from authorized saved snapshots | API export and rendered PDF | Unicode font required |

These features are implemented. Browser coverage is representative and the
matrix below records gaps.

## 3. Changes

- Backend adds saved-snapshot PDF rendering and a scoped export route in
  backend/app/services/case_report.py and backend/app/api/v1/workflow.py.
  The ledger and schema add a deterministic, separately labelled synthetic
  payroll history with distinct IDs.
- Frontend adds guided activity and impact journeys in
  frontend/src/components/Journeys.tsx. Guide, Intelligence, Activity, client,
  Cases, main and app.css refine entry, evidence, formatting and navigation.
- Tests and tools add backend/tests/test_submission.py,
  frontend/tests/submission.spec.ts, cloud/audit_submission.py and the two
  cloud/run_submission_*_browser.py runners.
- Dockerfile, cloud/guest/build.py, requirements files and gitignore support
  ReportLab 4.4.4 and the cloud Unicode font. No database schema migration.
- README, final guide, checklist, local check results and this report document
  the candidate. Existing graph, FIFO, model and threshold code remains intact.

## 4. Guided journey results

| Journey | Starting point and sequence | Result |
|---|---|---|
| Reported scam | Overview, scenario 0, reveal, network, trace, Copilot, save | Existing browser workflow passed. Fixture has five events, six accounts, INR 9,000 principal, 21,000 movement and zero unresolved. |
| Activity comparison | Overview, generated case5, SIM-0, Payroll reference, evidence, summary | Browser journey passed locally and on cloud image. Two synthetic periods are compared. |
| Workload | Overview, Model Evaluation simulator, change analysts from five to one, reset | Browser journey passed locally and on cloud image. Capacity changes from 240 to 48. |

No ID entry is required. Cloud browser automation measured network, Copilot
answer and export interactions at 1366 pixels at approximately 1.19, 3.21
and 4.47 seconds respectively. These are individual interaction timings,
not total human journey durations. The three-minute human target is unverified.
The final targeted 1366-pixel rerun measured 1.57 s for network, 4.40 s
for the answer and 6.20 s for export. These exceed some suggested targets.

## 5. Financial validation

Strict chronological FIFO allocates reported principal to observed paths.
Split-and-merge returned INR 13,000 reported, 12,000 attributable,
1,000 unresolved and 48,000 observed movement. Terminal allocation is the
same principal. Opening balances, competing funds and settlement evidence
are unavailable.

Evidence groups distinguish observations, reported information, calculations,
graph indicators, model interpretations, potential mitigation, unknowns and
verification requests. Payroll comparisons use frequency, peer recurrence,
timing and adjacent windows. Similarity cannot verify purpose.

The simulator multiplies daily volume by confusion counts divided by test
size. Capacity is floor(analysts × hours × 60 / minutes). Workload is alerts
× minutes / 60. Excess is max(0, alerts − capacity). Costs multiply the
corresponding review count by cost. The independent 1,000-row fixture produced
300 alerts, 100 false alerts, 50 misses, 50 hours, 240 capacity, 60 excess,
INR 30,000 full cost and INR 24,000 limited cost.

## 6. ML validation

The recorded benchmark has 9,504,852 synthetic transactions and
1,384,809 held-out rows. Chronological training, validation and test
partitions contain 6,690,227, 1,429,816 and 1,384,809 rows. CTGI combines
behavioural, graph, temporal and contextual predictors. BGT omits context.
The target is transaction-level Is_laundering. Raw IDs and outcome labels
are excluded from predictors.

| Frozen model | TN | FP | FN | TP | Precision | Recall | F1 | F2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| CTGI | 1,383,166 | 2 | 8 | 1,633 | 99.8777% | 99.5125% | 99.6947% | 99.5853% |
| BGT | 1,383,161 | 7 | 4 | 1,637 | 99.5742% | 99.7562% | 99.6651% | 99.7198% |

These are recorded results from reports/model_evaluation.json with thresholds
in artifacts/models/frozen.json. The prior ML validation report documents
independent frozen inference reproduction. This phase did not retrain or rerun
full held-out inference. Context improved precision and reduced recall at
the recorded operating points. Confirmed account labels, full cross-bank
visibility and real Indian banking validation are unavailable.

## 7. Test execution matrix

See the detailed matrix below. Suite passes establish their own assertions.
Individual requirements without a direct assertion remain partial or not run.
Retries are not counted as independent tests.

## 8. Performance

Local Windows TestClient, Python 3.11, synthetic fixture, three measurements
per operation. The final run measured dashboard 99.45 / 6.95 / 5.81 ms and
account 174.60 / 169.35 / 187.43 ms. One PDF took 645.62 ms and contained
28,219 bytes. See reports/submission_local_checks.json for individual values.
The first request includes initialization effects. Local Docker browser tests
used 512 MiB and 0.5 CPU. Sampled process high-water marks ranged from
170,948 to 193,972 kB. Largest sampled cgroup peak was 386,105,344 bytes.
Readiness launches ranged approximately 8.4–11.0 seconds. The image contained
11,590,594 bytes of analytical data and 396,375,011 bytes of Python
site-packages. No OOM events were reported in the sampled runs. Hosted
performance may differ.

## 9. Guest security

The cloud profile creates a guest session with an HTTP-only secure host
cookie and CSRF token. Absolute lifetime is two hours. SQLite queries scope
cases and evidence to the guest actor. Reset removes that guest's records.
Expiry cleanup runs on startup and periodically. Export routes use the same
scoped lookup. Writes are limited and validated. Local Copilot uses scoped
evidence. External AI stays disabled. Guest tests cover isolation, expiry,
reset, limits and admin denial. Never submit real customer data.

## 10. UI and accessibility

The forest-green and ivory theme remains. Overview has a collapsible entry,
three journey choices and an accessible activity table. The chart defaults
to a labelled square-root scale with a linear toggle. Evidence groups and
financial formatting reduce clutter. Browser checks cover 1440, 1366, 1280,
1024, 768 and 390 widths, keyboard and reflow. Screen-reader testing remains
incomplete. Actual local screenshots are in docs/screenshots/.

## 11. Deployment readiness

The local cloud package builds with Docker and its Vite UI builds separately.
Vercel serves the UI and proxies API requests to Railway. The backend needs
exact HTTPS origin and host allowlists, a fresh session secret, secure cookies,
trusted proxy configuration and a persistent absolute SQLite path on the
existing volume. Use the names in cloud/.env.production.example and
docs/phase9a_operations.md. Health and readiness are /api/v1/health and
/api/v1/readiness. Keep the cloud subset and frozen manifest together.

After approval, build a new isolated package with
python cloud/guest/build.py <new-name>. Back up the current deployment and
volume, verify restore, then deploy the reviewed API and built UI using the
existing projects and alias. Verify guest access, case ownership, PDF and
JSON downloads and all nine workspaces through the hosted URL. Roll back to
the previous deployment and restore the verified database backup if needed.
No hosting account or billing changes were made.

### Authorized deployment commands

These commands are instructions only. Run after approval and a verified
database backup. Use the existing linked service and Vercel project.

~~~powershell
.venv\Scripts\python.exe cloud/guest/build.py submission-next
docker build -t muletrace:submission-next .cloud-state/guest-submission-next/api
Set-Location .cloud-state/guest-submission-next/ui
npm.cmd ci
npm.cmd run build
Set-Location ../api
railway up --service muletrace-api --environment production --detach
Set-Location ../ui
vercel deploy --prod --scope dragneel13s-projects
~~~

Confirm project links and exact HTTPS origins before running. Do not upload
the workspace root. Use the existing volume and secrets. Rollback and verified
backup restoration procedures are in docs/MULETRACE_2.0_DEPLOYMENT_REPORT.md
and docs/phase9a_operations.md. Hosted checks remain mandatory after any switch.

## 12. Safe hackathon claims

| Claim | Evidence | Limitation | Safe wording |
|---|---|---|---|
| Model performance | Frozen evaluation artifact | Synthetic transaction test | High precision on the held-out synthetic benchmark |
| Account prioritization | Bounded heuristic | No confirmed account labels | Helps prioritize analyst review |
| Graph investigation | Directed motif engine | Partial coverage | Finds candidate patterns in observed transfers |
| Money tracing | FIFO reconciliation | Unknown balances | Estimates plausible attribution |
| Copilot | Scoped citations | Evidence coverage | Summarizes available evidence |
| Activity comparison | Synthetic reference assumptions | No verified business identity | Highlights similarities and gaps |
| Impact simulation | Frozen confusion matrices | Assumed rates and effort | Illustrates workload trade-offs |
| Banking feasibility | Working prototype | No institutional deployment | Decision-support research prototype |

Avoid claims of confirmed criminality, guaranteed recovery, proven savings,
production compliance or validated Indian banking performance.

## 13. Quality assessment

Local functionality and financial reconciliation have direct test evidence.
Independent usability has automated interaction coverage, without a human
study. UI and documentation support a guided demonstration subject to gaps
below. Online candidate readiness is unverified. Production banking readiness
is not assessed and requires independent validation, governance and security review.
For the locally exercised scope, functionality is 8/10 and financial
correctness 8/10 based on the regression and reconciliation checks. UI
discoverability is 7/10 based on automated journeys and responsive checks.
Human usability, hosted reliability and production banking readiness are
not assessed.

## 14. Outstanding issues

| Severity | Issue | Impact and reproduction | Resolution |
|---|---|---|---|
| P0 | Candidate not deployed | Public URL still serves the previous release | Obtain approval, back up and verify hosted candidate |
| P1 | Human timing and screen-reader study unavailable | Automated checks cover representative workflows | Run independent assistive-technology and judge walkthroughs |
| P1 | Cloud data coverage partial | Large graphs may omit relationships | Disclose scope and evaluate with authorized complete data |
| P2 | Long PDF visual review limited | Four-page sample rendered and first page inspected | Inspect larger snapshots and every page |
| P3 | No real-world account ground truth | Cannot validate mule identification | Establish independent institutional labels and temporal evaluation |

### Requirement matrix

| ID | Requirement | Expected | Actual | Status | Evidence | Remaining issue |
|---|---|---|---|---|---|---|
| A01 | Open application as a new guest. | Requested behaviour | Fresh guest and cookie verified | PASSED | cloud/guest/guest.spec.ts | None for the stated check |
| A02 | Verify successful dashboard loading. | Requested behaviour | Dashboard visible in workspace flow | PASSED | frontend/tests/workspace.spec.ts | None for the stated check |
| A03 | Start guided financial investigation. | Requested behaviour | Scam guide started and followed | PASSED | cloud/guest/phase3.spec.ts | None for the stated check |
| A04 | Explore independently. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| A05 | Open available scenarios. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| A06 | Navigate through every main module. | Requested behaviour | Nine workspaces visited | PASSED | frontend/tests/workspace.spec.ts | None for the stated check |
| A07 | Refresh the application. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| A08 | Verify browser back navigation. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| A09 | Change active dataset. | Requested behaviour | Dataset selection exercised | PASSED | frontend/tests/workspace.spec.ts | None for the stated check |
| A10 | Verify incompatible investigation state is cleared. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| B01 | Open reported scam. | Requested behaviour | Reported scenario opened | PASSED | cloud/guest/phase3.spec.ts | None for the stated check |
| B02 | Reveal transaction history. | Requested behaviour | Subsequent events revealed | PASSED | cloud/guest/phase3.spec.ts | None for the stated check |
| B03 | Inspect detected graph patterns. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| B04 | Verify account relationships. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| B05 | Trace the originating payment. | Requested behaviour | Trace created from original payment | PASSED | cloud/guest/phase3.spec.ts | None for the stated check |
| B06 | Verify financial calculations. | Requested behaviour | 13,000 = 12,000 + 1,000; movement 48,000 | PASSED | cloud/audit_submission.py | None for the stated check |
| B07 | Change hop limits. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| B08 | Inspect evidence. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| B09 | Open Copilot. | Requested behaviour | Local Copilot question and citations exercised | PASSED | frontend/tests/copilot.spec.ts | None for the stated check |
| B10 | Create a case. | Requested behaviour | Case creation exercised | PASSED | cloud/audit_submission.py | None for the stated check |
| B11 | Attach evidence. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| B12 | Generate PDF. | Requested behaviour | PDF generated and rendered locally | PASSED | backend/app/services/case_report.py; reports/submission_local_checks.json | None for the stated check |
| B13 | Export JSON. | Requested behaviour | JSON export returned successfully | PASSED | cloud/audit_submission.py | None for the stated check |
| B14 | Verify exported financial amounts. | Requested behaviour | PDF text contained four expected amounts | PASSED | local PyMuPDF inspection of .cloud-state/submission-qa/case-report.pdf | None for the stated check |
| C01 | Open legitimate payroll scenario. | Requested behaviour | Payroll comparison journey opened | PASSED | frontend/tests/submission.spec.ts | None for the stated check |
| C02 | Select payroll reference. | Requested behaviour | Payroll reference preselected | PASSED | frontend/tests/submission.spec.ts | None for the stated check |
| C03 | Inspect recurring relationships. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| C04 | Inspect historical comparison. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| C05 | Select merchant reference. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| C06 | Select account with insufficient data. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| C07 | Verify unavailable data handling. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| C08 | Inspect supporting and mitigating evidence. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| C09 | Confirm no automatic alert dismissal. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| C10 | Verify reference changes produce appropriate results. | Requested behaviour | Reference variants checked | PASSED | backend/tests/test_intelligence.py | None for the stated check |
| D01 | Open Impact Simulator directly. | Requested behaviour | Simulator opened through journey | PASSED | frontend/tests/submission.spec.ts | None for the stated check |
| D02 | Change analyst count. | Requested behaviour | One analyst gives 48 capacity | PASSED | frontend/tests/submission.spec.ts | None for the stated check |
| D03 | Change review duration. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| D04 | Change transaction volume. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| D05 | Change investigation cost. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| D06 | Verify BGT and CTGI comparison. | Requested behaviour | Frozen BGT and CTGI points queried | PASSED | cloud/audit_submission.py | None for the stated check |
| D07 | Verify mathematical calculations. | Requested behaviour | Independent 1,000-row formula fixture passed | PASSED | backend/tests/test_submission.py | None for the stated check |
| D08 | Test unsupported or invalid inputs. | Requested behaviour | Invalid and zero-minute inputs checked | PASSED | backend/tests/test_intelligence.py | None for the stated check |
| D09 | Verify reset functionality. | Requested behaviour | Reset assumptions clicked | PASSED | frontend/tests/submission.spec.ts | None for the stated check |
| D10 | Confirm model configuration remains unchanged. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| E01 | Select a random flagged transaction. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| E02 | Select a random account. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| E03 | Select an account with minimal history. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| E04 | Enter an invalid account reference. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| E05 | Inspect an account without outgoing activity. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| E06 | Change graph filters. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| E07 | Change money trace amount. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| E08 | Switch datasets. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| E09 | Inspect an empty investigation. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| E10 | Verify no fabricated evidence appears. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| F01 | Ask for unresolved principal. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| F02 | Ask for investigation limitations. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| F03 | Request supporting evidence. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| F04 | Ask for alternative explanations. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| F05 | Verify transaction references. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| F06 | Verify numerical consistency. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| F07 | Ask an unsupported question. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| F08 | Change investigation context. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| F09 | Verify old context is not incorrectly reused. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| F10 | Verify local fallback behaviour. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| G01 | Verify the existing ₹9,000 reported scam fixture. | Requested behaviour | Reported scam fixture exercised | PASSED | cloud/guest/phase3.spec.ts | None for the stated check |
| G02 | Verify the existing split-and-merge fixture. | Requested behaviour | Split and merge checked | PASSED | cloud/audit_submission.py | None for the stated check |
| G03 | Verify a circular transaction scenario. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| G04 | Verify incomplete transaction history. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| G05 | Verify unknown opening balances. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| G06 | Verify currency limitations. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| G07 | Verify identical timestamps. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| G08 | Verify bounded graph traversal. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| G09 | Verify terminal allocation. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| G10 | Verify principal is never double-counted. | Requested behaviour | Principal reconciliation checked | PASSED | cloud/audit_submission.py | None for the stated check |
| I01 | Backend startup. | Requested behaviour | Local and container startup completed | PASSED | cloud/run_submission_cloud_browser.py | None for the stated check |
| I02 | Temporary connection failure. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| I03 | User-initiated retry. | Requested behaviour | Controlled retry recovery exercised | PASSED | cloud/guest/phase3.spec.ts | None for the stated check |
| I04 | Slow API response. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| I05 | Duplicate button click. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| I06 | Case save failure. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| I07 | Independent guest sessions. | Requested behaviour | Independent guest sessions tested | PASSED | cloud/guest/guest.spec.ts | None for the stated check |
| I08 | Guest session expiry. | Requested behaviour | Expiry tested with isolated database | PASSED | cloud/guest/check.py | None for the stated check |
| I09 | Refresh during investigation. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| I10 | Missing optional AI provider. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| I11 | Missing optional evaluation artifact. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |
| I12 | PDF generation failure. | Requested behaviour | Related regression suite executed | PARTIAL | frontend/tests or cloud/guest/phase3.spec.ts; backend/tests | Dedicated assertion or full scope remains to be verified |

Total unique IDs: 86. PARTIAL: 56, PASSED: 30.
FAILED: 0; BLOCKED: 0. Partial checks are not counted as passes.

### Additional execution results

- Backend unittest discovery: 46 passed in 56.421 s.
- Core unittest discovery: 28 passed in 79.136 s.
- Cloud guest security: 5 passed in 0.839 s.
- Local browser suite: 4 passed in 2.5 min after copying OneDrive placeholder files to regular files.
- Cloud browser suite: 14 passed, 1 failed on an obsolete sign-out expectation. The runner was corrected to use the existing guest test contract, and the remaining workspace test passed in 1.3 min. The separate guest isolation test passed.
- TypeScript and Vite production builds passed for the local and cloud UI. Docker build passed.
- Local audit: 9 checks passed. The final four-page PDF was rendered with PyMuPDF; the rupee glyph and four amounts were extracted and the first page visually inspected.
- Accessibility group H: desktop, laptop, tablet and mobile viewport tests passed in the cloud suite at 1440, 1366, 1280, 1024, 768 and 390 widths. Keyboard and reflow tests passed. Full screen-reader verification remains open.
- Additional checks: 3 focused Python tests passed. No hosted tests were run in this phase.
- Final targeted cloud checks passed for guided activity and impact, guest
  isolation and PDF ownership. The final cloud UI production build passed
  after formatting and completion-action changes.
- The final cloud scam journey passed at 1366 pixels in 37.9 s including
  setup and teardown. Initial baseline integration execution was interrupted
  by a restricted Windows loopback socket. The subsequent suites ran with
  local loopback permission.
