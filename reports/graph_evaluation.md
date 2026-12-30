# Phase 4 graph evaluation

Build and query measurements are for local synthetic data. 9,504,852 source edges.

Case | Nodes | Edges | Candidate | Patterns | Terminal INR | Strict
--- | --- | --- | --- | --- | --- | ---
0 | 6 | 5 | True | ['fan_out', 'pass_through', 'split'] | 9000.0 | True
1 | 7 | 8 | True | ['fan_in', 'fan_out', 'merge', 'pass_through', 'split'] | 12000.0 | True
2 | 3 | 5 | True | ['cycle', 'pass_through', 'reciprocal'] | 5000.0 | True
3 | 3 | 2 | False | [] | 300.0 | True
4 | 121 | 120 | False | ['fan_out'] | 21500.0 | True

## Measurements

- build = {'edges': 9504852, 'alerts': 10351, 'seconds': 150.9229679000564, 'peak_bytes': 2582274048}
- query_ms = [492.53, 493.49, 489.31, 643.41, 656.47]
- account = 1009483043
- transaction = 2146
- response_bytes = 137088
- nodes = 40
- edges = 150
- limited = True
- seconds = 3.1047372999601066
- peak_bytes = 290787328

See [methods](../docs/graph_engine.md). These are fixture checks only.