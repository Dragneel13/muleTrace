# Data dictionary

All tables are Zstandard Parquet. See the [audit](../reports/dataset_audit.md) for types, observed values, counts and missingness.

## Source and processed tables

- raw/stage contains all 12 source fields as strings with lowercase names. date and time are separate. transaction_id is the one-based data record number, excluding the header. It is unique within the CSV digest, including for identical events.
- processed/transactions contains transaction_id, event_at (naive timestamp, second precision), sender_account and receiver_account (opaque strings), amount (double in payment_currency), payment_currency and received_currency (source names), sender_bank_location and receiver_bank_location (countries), and payment_type (source category). No second settlement amount is supplied.
- processed/labels uses transaction_id to key is_laundering (0 negative, 1 positive) and laundering_type (original pattern including normal patterns and source spellings). Both are outcome data.
- processed/india_source retains the original string values and transaction_id for accepted events with at least one bank in India. Join labels by ID only for evaluation.
- processed/rejected contains raw fields including outcomes, parsed event_at and value_amount, and pipe-separated reasons. Treat as restricted audit data.

## Demo only

- transactions retains the same keys, endpoints and times. source_amount, source_payment_currency, source_received_currency, source_sender_country, source_receiver_country and source_payment_type carry benchmark metadata. sim_country applies to both banks. sim_amount_inr and sim_channel are display values. simulation is localized.
- controls contains additional simulated events with negative IDs and SIM- account IDs. simulation is additional. Use UNION ALL BY NAME inside the demo only. Source fields are unavailable for controls.
- accounts.account_id is the common endpoint key. bank_id links to banks.bank_id and its fictional sim_name. sim_city, sim_profile and sim_opened_at describe a simulated account, never a verified person.
- sessions uses transaction_id as a one-to-one digital session key. account_id is the sender, device_id references devices, sim_started_at is the start. devices.device_id identifies a device with sim_os and sim_first_seen. Shared devices can link multiple senders.
- complaints uses transaction_id as a unique event reference with sender account_id, sim_reported_at and sim_reason. These are simulated queries without adjudication.
- All metadata tables carry simulated=true. evaluation_truth keys the two outcome fields by transaction_id with origin benchmark or additional. No account status is inferred.
