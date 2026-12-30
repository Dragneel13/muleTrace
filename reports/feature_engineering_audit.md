# CTGI benchmark audit

72 predictors plus transaction_id and event_at. Hive readers also infer period. Only registry predictors are approved.

- behavioural **42**
- context **8**
- temporal **15**
- graph **7**

## Chronological support

Period | Rows | Negative | Positive | First | Last | Bytes
--- | --- | --- | --- | --- | --- | ---
train | 6,690,227 | 6,683,431 | 6,796 | 2022-10-07 10:35:19 | 2023-05-19 23:59:59 | 749,405,736
validation | 1,429,816 | 1,428,380 | 1,436 | 2023-05-20 00:00:01 | 2023-07-06 23:59:58 | 179,857,579
test | 1,384,809 | 1,383,168 | 1,641 | 2023-07-07 00:00:00 | 2023-08-23 10:57:12 | 176,650,215

## Full build

97.23 seconds including temporary file cleanup. Peak process working set 1260.2 MiB. Compressed output 1,105,913,530 bytes. Verification and sample excluded. DuckDB buffer budget differs from process memory.

## Passed full-data checks

- Unique and aligned transaction keys across features, source and labels
- Exact source timestamps and partition boundaries
- Registry matches physical predictors and types
- Positive elapsed times when present and directional degree bounds

## Training examples

transaction_id | event_at | amount | sender_events | receiver_events | sender_amount_mean | sender_last_seconds | pair_events | reverse_events | sender_events_86400s
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
1 | 2022-10-07 10:35:19 | 1459.15 | 0 | 0 | NULL | NULL | 0 | 0 | 0
131 | 2022-10-07 10:40:10 | 8096.81 | 1 | 1 | 7883.2998046875 | 99 | 1 | 0 | 1
300 | 2022-10-07 10:45:46 | 12678.0 | 5 | 1 | 8902.494140625 | 48 | 1 | 0 | 5

See [feature definitions and limitations](../docs/ctgi_feature_engineering.md).
