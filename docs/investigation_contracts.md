# investigation-v1

Local Python results serialize as JSON. See data/investigations/case0.json through case4.json and benchmark.json after running the investigation module.

- timeline is the canonical edge array sorted by ts and id. ts is integer seconds from a naive 1970 origin with no timezone claim. src and dst are opaque strings. amount uses currency. received is a currency name only. channel and provenance travel with each edge. Model fields are nullable. Synthetic fixtures use negative IDs. Keep benchmark and replay views separate.
- accounts contains id, transactions, peers, patterns, priority, factors, mitigation, peak_score and unavailable. Link transaction IDs to timeline for times, counterparties, devices, banks, score versions and provenance. Null priority on an edge means no model. Zero account points means no net evidence under these rules.
- networks keys are local weak components named by smallest account ID. Scope identifiers to the selected snapshot. lead links to the contributing account. Members link to timestamps, pattern context and unavailable information. components contains weak, strong and communities arrays. alerts references thresholded transactions. volume sums unique edges per payment currency.
- patterns contains type, focus, accounts, transactions, inclusive window, observed duration and count, explanation, strength, context and limitation. Source_history entries (JSON key source_history) link to benchmark features by id. Demo source history is replay only. explanation is optional and computed on demand by src.models.batch_score.explain using a verified source ID.
- limited signals truncation. frontier names unexpanded accounts. Empty results do not rule out activity.
- trace uses decimal strings for amounts. links hold observed and allocated values, parts with ordered transaction ID paths, and original directions even for backward searches. terminals identify retained path lots. tied_batches and excluded_currency flag ambiguity. Never sum path prefixes as additional principal.
- All priorities and factors are investigative aids. Links to a simulated device or a review group are not adjudications.
