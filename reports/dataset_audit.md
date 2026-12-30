# SAML-D audit

Team JagteRaho | MuleTrace AI | Incursion 2027 FZ-2

## source

field | value
--- | ---
csv_sha256 | 5b71ce2ea7b47fe6f19da1aa151776b04ec74560a852c2c077df91d20b8b4ef9
bytes | 996168850
columns | 12
records | 9504852

## schema

field | value
--- | ---
Time | VARCHAR
Date | VARCHAR
Sender_account | VARCHAR
Receiver_account | VARCHAR
Amount | VARCHAR
Payment_currency | VARCHAR
Received_currency | VARCHAR
Sender_bank_location | VARCHAR
Receiver_bank_location | VARCHAR
Payment_type | VARCHAR
Is_laundering | VARCHAR
Laundering_type | VARCHAR

## clean schema

field | value
--- | ---
transaction_id | BIGINT
event_at | TIMESTAMP
sender_account | VARCHAR
receiver_account | VARCHAR
amount | DOUBLE
payment_currency | VARCHAR
received_currency | VARCHAR
sender_bank_location | VARCHAR
receiver_bank_location | VARCHAR
payment_type | VARCHAR

## missing or blank

field | value
--- | ---
Time | 0
Date | 0
Sender_account | 0
Receiver_account | 0
Amount | 0
Payment_currency | 0
Received_currency | 0
Sender_bank_location | 0
Receiver_bank_location | 0
Payment_type | 0
Is_laundering | 0
Laundering_type | 0

## invalid including missing

field | value
--- | ---
timestamp | 0
direction | 0
amount | 0
payment_currency | 0
received_currency | 0
location | 0
payment_type | 0
label | 0

## coverage

field | value
--- | ---
accepted | 9504852
first_event | 2022-10-07 10:35:19
last_event | 2023-08-23 10:57:12
active_days | 321
backward_steps | 0
adjacent_ties | 1750941

## India

field | value
--- | ---
involved | 54455
domestic | 77
rupee_either_side | 68283
involved_positive | 177

## payment_type

payment_type | n | pct
--- | --- | ---
Credit card | 2012909 | 21.1777
Debit card | 2012103 | 21.16922
Cheque | 2011419 | 21.162023
ACH | 2008807 | 21.134543
Cross-border | 933931 | 9.825834
Cash Withdrawal | 300477 | 3.161301
Cash Deposit | 225206 | 2.369379

## received_currency

received_currency | n | pct
--- | --- | ---
UK pounds | 8783655 | 92.412328
Euro | 231911 | 2.439922
Pakistani rupee | 45993 | 0.48389
Yen | 45814 | 0.482006
Moroccan dirham | 45748 | 0.481312
Albanian lek | 45736 | 0.481186
Mexican Peso | 45255 | 0.476125
Naira | 45046 | 0.473926
Indian rupee | 43757 | 0.460365
US dollar | 43664 | 0.459386
Swiss franc | 42931 | 0.451675
Dirham | 42797 | 0.450265
Turkish lira | 42545 | 0.447613

## is_laundering

is_laundering | n | pct
--- | --- | ---
0 | 9494979 | 99.896127
1 | 9873 | 0.103873

## is_laundering,laundering_type

is_laundering | laundering_type | n | pct
--- | --- | --- | ---
0 | Normal_Small_Fan_Out | 3477717 | 36.58886
0 | Normal_Fan_Out | 2302220 | 24.221524
0 | Normal_Fan_In | 2104285 | 22.139061
0 | Normal_Group | 528351 | 5.55875
0 | Normal_Cash_Withdrawal | 305031 | 3.209214
0 | Normal_Cash_Deposits | 223801 | 2.354597
0 | Normal_Periodical | 210526 | 2.214932
0 | Normal_Plus_Mutual | 155041 | 1.631177
0 | Normal_Mutual | 125335 | 1.318642
0 | Normal_Foward | 42031 | 0.442206
0 | Normal_single_large | 20641 | 0.217163
1 | Structuring | 1870 | 0.019674
1 | Cash_Withdrawal | 1334 | 0.014035
1 | Deposit-Send | 945 | 0.009942
1 | Smurfing | 932 | 0.009806
1 | Layered_Fan_In | 656 | 0.006902
1 | Layered_Fan_Out | 529 | 0.005566
1 | Stacked Bipartite | 506 | 0.005324
1 | Behavioural_Change_1 | 394 | 0.004145
1 | Bipartite | 383 | 0.00403
1 | Cycle | 382 | 0.004019
1 | Fan_In | 364 | 0.00383
1 | Gather-Scatter | 354 | 0.003724
1 | Behavioural_Change_2 | 345 | 0.00363
1 | Scatter-Gather | 338 | 0.003556
1 | Single_large | 250 | 0.00263
1 | Fan_Out | 237 | 0.002493
1 | Over-Invoicing | 54 | 0.000568

## imbalance

field | value
--- | ---
negatives_per_positive | 961.7116378000608

## amount by payment currency

payment_currency | n | minimum | p50 | p95 | maximum
--- | --- | --- | --- | --- | ---
UK pounds | 9099293 | 3.73 | 6046.22 | 21933.07 | 12618498.4
Euro | 117164 | 9.15 | 7640.075000000001 | 25478.66 | 995675.88
Turkish lira | 27996 | 15.25 | 7227.9400000000005 | 24162.53 | 990051.52
Swiss franc | 27492 | 14.01 | 7535.01 | 24693.25 | 6812158.18
Dirham | 27263 | 17.17 | 7159.57 | 23721.16 | 956193.0
Pakistani rupee | 27196 | 10.14 | 7585.455 | 24071.28 | 893360.76
Naira | 27143 | 13.91 | 7651.66 | 23966.67 | 980326.83
US dollar | 26061 | 20.23 | 7547.39 | 23441.67 | 881277.95
Yen | 25562 | 10.47 | 7175.765 | 23644.39 | 828398.2
Moroccan dirham | 25395 | 18.17 | 7398.51 | 24259.88 | 5881588.23
Mexican Peso | 24852 | 5.9 | 7393.635 | 25555.03 | 1928846.51
Albanian lek | 24778 | 18.82 | 7154.415 | 23858.39 | 935820.72
Indian rupee | 24657 | 13.41 | 7317.02 | 24061.24 | 985678.03

## graph

field | value
--- | ---
accounts | 855460
senders | 292715
receivers | 652266
both_roles | 89521
directed_pairs | 887497
repeat_events | 8617355
self_transfers | 0
max_out_degree | 60
max_in_degree | 50
median_out_degree | 0.0

## exact duplicates

field | value
--- | ---
repeated_groups | 0
rows_in_groups | 0
excess_rows | 0

## limitations

field | value
--- | ---
target | Only transaction outcomes exist. Connectivity does not establish mule status.
leakage | Exclude both labels, IDs, future graph activity, complaints and demo copies. Pattern names encode outcomes.
absent | No verified customer, KYC, account opening, bank ID, device, session or complaint history.
scope | Raw counts except accepted coverage, amounts and graph. No timezone supplied. See docs/data_provenance.md.

## proposed windows

period | n | positives
--- | --- | ---
1 train | 6690227 | 6796
2 validation | 1429816 | 1436
3 test | 1384809 | 1641

## demo only

field | value
--- | ---
accounts | 855581
banks | 12
complaints | 9617
controls | 120
devices | 269708
evaluation_truth | 9504972
sessions | 2942858
transactions | 9504852
