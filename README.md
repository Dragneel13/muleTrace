# MuleTrace AI

Team JagteRaho | Incursion 2027 | FZ-2 MuleTrace India

## Phase 9A cloud demo preparation

The Windows offline application below remains independent. Cloud staging uses a selected synthetic subset, a session gate and a persistent SQLite volume. No public deployment has been authorized. Use the [verification report](reports/phase9a_verification.md) for the complete regression commands and the [operator guide](docs/phase9a_operations.md) for costs, credentials, staging, backups and release gates. Do not deploy the repository root or an old deployment branch.

From the repository root with the prepared offline data, Python environment and Docker Desktop available, verify locally.

~~~powershell
.venv\Scripts\python cloud/check_lineage.py
.venv\Scripts\python cloud/stage.py qa.example.invalid --name local-qa
docker build -t muletrace:9a .cloud-state/local-qa/api
~~~

Use a new staging name on each run. If the ignored bundle is absent, build it first with `.venv\Scripts\python cloud/prepare.py` from the frozen full offline workspace. Back up an existing bundle before replacing it. No training or external API is required.

## Phase 8 local release

This workspace includes a frozen transaction model and synthetic investigation demo. No model training, internet connection or cloud key is needed to run the prepared bundle.

1. Double-click **Start MuleTrace.cmd**. The launcher checks prerequisites, backs up an existing SQLite database, serves the prebuilt Vite frontend and FastAPI together and opens [the local demo](http://127.0.0.1:5188/).
2. Start with [the walkthrough](docs/demo_walkthrough.md). Use [judge Q&A](docs/judge_qa.md) for the scope of each claim.
3. Double-click **Stop MuleTrace.cmd** for a graceful shutdown. This controls the launcher instance only. Stop separately started development servers from their own terminals.

The default case file is data/application.sqlite. Backups stay beside it. Never publish data, backups, local logs or API keys. Stop the app before restoring a verified copy. Keep the current file under a new name. For troubleshooting see data/launcher-5188.log. If the port is occupied, set MULE_LOCAL_PORT consistently for both commands. Use only one server against the same SQLite file at a time. MULE_NO_BROWSER=1 suppresses the browser and pause for automated checks.

### Recover prerequisites

From the repository root use Python 3.11 and Node 24 for initial setup. Package installation requires a trusted local cache or connectivity. Restore missing analytical stores, frozen artifacts, model reports and configuration from the matching release archive. They are intentionally excluded in part from Git. Do not run the historical training instructions to repair a demo.

~~~powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
Set-Location frontend
npm.cmd ci
npm.cmd run typecheck
npm.cmd run build
Set-Location ..
& '.\Start MuleTrace.cmd'
~~~

Keep VITE_API_BASE unset for this bundle. Rebuild after frontend changes. The developer preview uses separate servers on 5173 and 8000. See [QA commands and evidence](reports/release_verification.md), [architecture](docs/project_architecture.md) and [staging prerequisites](docs/deployment_readiness.md). No public hosting has been authorized.

## Historical pipeline reference

These sections explain dataset and model construction for research. They are separate from release startup.

## Rebuild on Windows

Use Python 3.11, several GB of spare disk for data and temporary files, and exactly one ZIP containing SAML-D.csv in the root or data/raw. Run from the repository root in PowerShell.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m src.data.stage
.venv\Scripts\python -m src.data.clean
.venv\Scripts\python -m src.data.demo
.venv\Scripts\python -m src.data.audit
.venv\Scripts\python -m unittest discover -s tests -v
```

Stop on any error. Rebuild downstream outputs after changes. Generated files are overwritten in place. Tests expect the complete supplied dataset with zero rejections. DuckDB uses a 2 GB buffer budget and local spill. Physical output order is unspecified except for staging. Sort by event_at and transaction_id for replay.

Start with the [audit](reports/dataset_audit.md), [dictionary](docs/data_dictionary.md), [provenance](docs/data_provenance.md), [architecture](docs/project_architecture.md) and [future interface](docs/ui_design_spec.md). Only data/processed/transactions.parquet is the benchmark input table. Keep keys out of predictors.

## Phase 2

See [CTGI feature engineering](docs/ctgi_feature_engineering.md) for build and verification commands and the [feature audit](reports/feature_engineering_audit.md) for measured output. No model is trained.

## Phase 3

Use Python 3.11 and the pinned requirements above after generating Phase 2. Run training and evaluation only once in a fresh reproduction workspace. Existing frozen outputs block replacement. Use the report command alone to regenerate plots.

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m src.models.train
.venv\Scripts\python -m src.models.evaluate
.venv\Scripts\python -m src.models.report
.venv\Scripts\python -m unittest discover -s tests -v
```

For inference use the frozen model with an approved historical feature record.

```python
from src.models.predict import Engine
engine = Engine()
record = {name: feature_row[name] for name in engine.cols}
prediction = engine.predict(record)
batch = engine.batch([record])
```

Read the [model card](docs/model_card.md) and [benchmark results](reports/model_evaluation.md). Generated model files under artifacts/models are local and excluded from Git.

## Phase 4

With the existing Phase 2 datasets and frozen Phase 3 artifacts in place, run from the project root.

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m src.graph.builder
.venv\Scripts\python -m src.graph.investigation
.venv\Scripts\python -m unittest discover -s tests -v
```

The builder replaces generated graph files. Skip it to reuse the verified snapshot.

```python
from src.graph.store import Store
from src.graph.evidence import investigate
from src.graph.investigation import follow
store = Store()
graph = investigate(store, "1009483043", hops=2, edges=150)
trail = follow(store, seed=2146, direction="forward", hops=3)
replay = investigate(Store(demo=True), "1009483043", hops=1)
```

See [graph methods](docs/graph_engine.md), [contracts](docs/investigation_contracts.md) and [evaluation](reports/graph_evaluation.md).

## Phase 5 local backend

Run from the project root with the existing frozen artifacts and generated graph data. Use only on a trusted local machine. No remote authentication is implemented.

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers --no-access-log
```

Open http://127.0.0.1:8000/docs and check /api/v1/readiness. Stop with Ctrl+C. Run checks in a separate terminal.

```powershell
.venv\Scripts\python -m unittest discover -s tests -v
.venv\Scripts\python -m unittest backend.tests.test_api -v
.venv\Scripts\python -m backend.tests.live
```

See [API contracts](docs/api_contracts.md), [backend architecture](docs/backend_architecture.md) and [loopback results](reports/backend_evaluation.md).

## Phase 6 | Local React application

Use Python 3.11 with the existing Phase 1-5 data, frozen artifacts and graph tables. Node 24 and Chrome were used for verification. Open two PowerShell terminals at the repository root.

Terminal 1 (the optional preparation step creates local dashboard and alert indexes and the display PR series):

```powershell
.venv\Scripts\python -m backend.tests.prepare_ui
.venv\Scripts\python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers --no-access-log
```

Terminal 2:

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Use http://localhost:5173 (the allowed browser origin). Stop each server with Ctrl+C. Do not expose the demo publicly. Build with npm.cmd run build and run the isolated Chrome integration workflow with npm.cmd test from frontend. See [frontend architecture](docs/frontend_architecture.md) and [browser verification](reports/frontend_evaluation.md).

## Phase 7 local investigation copilot

With Phase 5 stores and frozen artifacts available, start from the repository root in PowerShell.

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
$env:COPILOT_PROVIDER="local"
.venv\Scripts\python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers --no-access-log
```

In a second terminal from the same root run the following.

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open [the local workspace](http://localhost:5173/#/alerts?dataset=benchmark&tx=2146), open Copilot and select the suggested explanation. Switch datasets explicitly to review independent scenarios.

Optional Gemini evidence ordering requires a fresh server-side credential. Use a secret manager or secure prompt. Environment variables must be set before starting Uvicorn. The example environment file is a reference only. Choose a model available to your account supporting structured JSON using the [Google quickstart](https://ai.google.dev/gemini-api/docs/quickstart).

```powershell
$env:COPILOT_PROVIDER="gemini"
$env:GEMINI_MODEL=Read-Host 'Available model ID'
$env:GEMINI_API_KEY=[System.Net.NetworkCredential]::new('',(Read-Host 'Rotated key' -AsSecureString)).Password
$env:COPILOT_TIMEOUT_SECONDS="8"
$env:COPILOT_MAX_EVIDENCE_ITEMS="16"
```

Enable the cloud checkbox only for authorized synthetic review. The server still computes every factual claim. Live provider verification is pending. Keep the unauthenticated application local.

Run regressions from the root with local mode enabled.

```powershell
.venv\Scripts\python -m unittest discover -s tests -v
.venv\Scripts\python -m unittest backend.tests.test_api -v
.venv\Scripts\python -m backend.tests.test_copilot
Set-Location frontend
npm.cmd run build
npm.cmd test
```

See [architecture](docs/copilot_architecture.md) and [evaluation and screenshots](reports/copilot_evaluation.md).
