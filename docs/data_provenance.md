# Provenance and simulation contract

Team-provided archive (3).zip contains synthetic SAML-D.csv. No external data was added. Publication rights and upstream version were not independently established. Verify licensing before redistribution. The audit records SHA-256 of the uncompressed member. Extraction uses exclusive creation and compares bytes by digest on each run. Retain both originals.

## Validation

Single-threaded CSV ingestion preserves record order and leading zeroes. Schema or structural CSV errors stop ingestion. Semantic failures go to rejected with all applicable reasons. Require exact YYYY-MM-DD HH:MM:SS round-trip, finite positive amount, both currencies in the 13-name source vocabulary in clean.py, nonblank countries, payment type and pattern, numeric string endpoints and a binary outcome. Direction follows sender to receiver, including cash categories. It cannot be independently verified. Count loops without rejecting them. Exact duplicates compare all 12 decoded strings after hash candidate selection. Never deduplicate.

The cleaned double may approximate long decimal strings. Use staging for exact text. No timezone or historical FX is assumed. India involvement means either bank location is India, domestic means both. Currency is counted separately. A bank location does not establish customer residence.

## Reproducible demo

DuckDB 1.4.3 hash with seed 2027 and fixed field salts in demo.py assigns stable attributes by key, independent of row order. Pin the version because hash implementations can change. Reproducibility refers to values keyed by ID, not physical Parquet bytes.

- Map both endpoints to India for display without changing IDs, direction or timestamps. Multiply every source amount by 10 regardless of currency and round to two decimals for simulated INR. This arbitrary scale is unrelated to exchange rates and does not support cross-currency value analysis.
- Cash, card and cheque retain their category with a SIM prefix. ACH and cross-border become simulated NEFT above 100,000 simulated INR. Otherwise one hash bucket of three gets simulated IMPS and the rest simulated UPI. These are fictional routing choices.
- Assign one of 12 fictional banks and eight cities uniformly by separate hashes. Approximate profile shares are 10% business, 30% salary and 60% savings. Start accounts 30 to 1,829 days before first observed use. This backfill depends on observation history and must stay outside predictors.
- Each simulated electronic transfer has a session starting 30 seconds earlier. About 5% of senders draw from 8,000 shared devices. Others use a primary device with about 5% secondary usage. First use sets device history. OS mix is roughly 80% Android and 20% iOS. Sessions may overlap. These are simulated relationships, not observed device fingerprints.
- About one in 1,000 transfers gets a payment query two days later, potentially beyond the observation window. No outcome drives generation. Display complaints only after their report time.
- An isolated fictional business pays 120 salary accounts every two seconds starting just after 09:00 on July 31, 2023. Payment i is 21,000 plus 500 times (i modulo 37) in simulated INR. This legitimate burst tests false positives by construction. Its IDs and pattern reveal the scenario. Exclude it from model fitting and benchmark metrics.

The generator reads labels only to export evaluation truth. No simulated profile, complaint, bank, device or channel establishes misconduct. There are no verified mule labels, real identities, KYC records or observed login histories. The demo cannot validate effectiveness on Indian production traffic.
