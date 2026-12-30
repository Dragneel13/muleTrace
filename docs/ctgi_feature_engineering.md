# Phase 2 | Temporal graph features

The only build input is processed/transactions.parquet. Each directed edge is a transaction with its key, event time, amount, payment and received currency, channel and two string endpoints. The graph is implicit in this edge list. No demo tables, complaint data, geography, account profiles or outcome fields are read. No preprocessing is fitted. The registry's simulated=false means derived from benchmark observations, which are themselves synthetic.

## Execution

From the project root after Phase 1, run in PowerShell.

```powershell
.venv\Scripts\python -m unittest discover -s tests -p test_features.py -k GraphFixture
.venv\Scripts\python -m src.features.build --sample
.venv\Scripts\python -m src.features.build
.venv\Scripts\python -m src.features.audit
.venv\Scripts\python -m unittest discover -s tests -v
```

Use DuckDB as pinned in requirements.txt. configs/features.json sets the buffer budget, threads, account shard count and ascending positive integer windows in seconds. The sample sorts by timestamp and ID and uses 20,000 events in temporary storage. Rebuilds replace matching block files. Do not consume an interrupted run. Use a fresh output directory if changing the source snapshot. Allow several GB of local temporary space. DuckDB may allocate memory beyond the buffer budget. Lower thread count or increase shards on constrained machines. A single exceptionally active account cannot be split by hashing.

## Computation and time contract

Each edge becomes two incidences, outgoing side 1 and incoming side 0. Hashing by account keeps both roles and all periods together. For each shard, SQL RANGE windows on integer seconds include [t-W,t) or all available seconds before t. This requires the audited second-resolution timestamps. Never round subsecond production data into this scheme. Windows exclude every peer at the current timestamp. One representative per ordered account pair marks the first interaction, breaking ties by ID only to avoid double counting. This marker contributes to degrees only at later seconds. Files are joined back by key in million-ID blocks and routed by source time. Input order and block numbers do not define history.

No future edges are needed to evaluate these formulas. Online parity would require collecting a complete timestamp batch, scoring against prior state and then updating state. This implementation is an offline sharded rebuild, without a persistent streaming state store. Counts are exact. Parallel floating point accumulation can cause tiny numerical variation. Compare numeric values with tolerance and compare rows by ID, not by file order or bytes.

## Feature reference

[Registry](../reports/feature_registry.json) contains the exact SQL, types, dependencies, category and approval for every column. In its expressions node denotes an endpoint, peer the opposite account, t epoch seconds, a node history, m node history in current payment currency, h node history with current channel. First_edge marks the first distinct directed relationship. Forward and reverse counts and times are computed in the sender's node-peer history.

Current features include source amount, hour_of_day (0 to 23 without timezone adjustment), currency_change (payment and received currencies differ) and seven binary channel indicators. Channel indices 0 through 6 mean ACH, Cash Deposit, Cash Withdrawal, Cheque, Credit card, Cross-border and Debit card respectively. This fixed source vocabulary requires review if new channels appear.

Both sender_ and receiver_ prefixes describe the account across both historical roles.

| Suffix | Definition |
| --- | --- |
| events, in_events, out_events | All prior incidences, incoming events and outgoing events |
| history_seconds, last_seconds | Seconds since first and latest prior account activity |
| in_degree, out_degree | Distinct prior incoming and outgoing neighbours, respectively |
| in_volume, out_volume | Prior source amount sums by direction in current payment currency |
| currency_events, currency_share | Prior events in current payment currency and their fraction of account activity |
| amount_mean, amount_sd | Mean and sample standard deviation in that currency |
| amount_delta, amount_z | Current amount minus that mean, and difference divided by positive sample deviation |
| channel_0_share through channel_6_share | Historical fraction in each channel |
| channel_share | Historical fraction matching this event's channel |
| events_3600s, events_86400s, events_604800s, events_2592000s | Counts over one hour, day, week and 30 days |
| pace_change | Shortest-window count minus second-window count scaled to the shortest duration |

Pair features refer to the current direction. pair_events and reverse_events count earlier edges in each direction. reciprocal flags any previous reverse edge, identifying a potential two-edge return with the present transfer. pair_last_seconds and reverse_last_seconds measure time since each direction was last observed. pair_share divides pair_events by all outgoing sender events. Repeated edges remain distinct.

No history gives zero counts and NULL elapsed times, volumes, means and shares. A known account can have zero channel or currency share. Sample deviation needs two observations. Standardized deviation also needs positive dispersion. Availability is conveyed by counts and NULLs. No missing value or relationship alone establishes risk. Earlier activity before the observation period is unknown. Self-loops would count as two incidences and require separate handling if introduced. The source contains none.

## Limits and planned evaluation

Payment currency indexes all historical amount comparisons, even for incoming edges. They describe originating payment value, never an inferred amount received. The current raw amount has no FX normalization. Compare a sensitivity run without raw monetary magnitudes. One-hop degrees and reverse-edge patterns are local summaries. No path tracing, exact triangles, PageRank or community assignments were computed. Future investigation could search a bounded number of recent neighbours at query time with a time cutoff and report truncation.

Use only approved registry names. transaction_id and event_at are evidence keys and Hive period is partition metadata. Keep processed/labels separate. The target is transaction is_laundering. Neither it nor laundering_type belongs in predictors. Split on naive calendar days as in [architecture](project_architecture.md). Earlier unlabelled events carry across boundaries. No oversampling or random splitting occurred.

For Phase 3 compare behavioural alone, behavioural plus graph, behavioural plus temporal and all categories on identical windows. Fit preprocessing and class weighting using training alone. Use forward validation within training for tuning, validation for threshold selection, then a single locked test assessment. Report average precision, precision and recall at review capacity, calibration and cold-start results. Ablation categories overlap conceptually because historical features inherently use time. No account guilt or production efficacy can be inferred.
