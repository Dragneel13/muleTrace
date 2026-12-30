# Loopback verification

Two Uvicorn lifecycles with the SQLAlchemy pool disposed between them. Synthetic data only.

Method | Path | Status | ms | Bytes | Local response
--- | --- | --- | --- | --- | ---
GET | readiness | 200 | 155.85 | 77 | data\http-check-1798613905078126900\00.json
GET | dashboard | 200 | 8.7 | 21613 | data\http-check-1798613905078126900\01.json
GET | alerts?limit=1&ascending=true | 200 | 47.54 | 424 | data\http-check-1798613905078126900\02.json
GET | alerts/2146 | 200 | 191.44 | 467 | data\http-check-1798613905078126900\03.json
GET | accounts/1009483043 | 200 | 68.32 | 57846 | data\http-check-1798613905078126900\04.json
POST | investigations/network | 200 | 121.28 | 26381 | data\http-check-1798613905078126900\05.json
POST | investigations/expand | 200 | 104.99 | 47687 | data\http-check-1798613905078126900\06.json
POST | investigations/patterns | 200 | 101.77 | 47657 | data\http-check-1798613905078126900\07.json
POST | traces | 200 | 222.84 | 69932 | data\http-check-1798613905078126900\08.json
GET | transactions/2146/explanation | 200 | 161.42 | 1506 | data\http-check-1798613905078126900\09.json
POST | cases | 200 | 205.49 | 215 | data\http-check-1798613905078126900\10.json
POST | cases/08dfba050f864f9bb15820a80a5ece38/entities | 200 | 14.81 | 50581 | data\http-check-1798613905078126900\11.json
POST | cases/08dfba050f864f9bb15820a80a5ece38/entities | 200 | 14.9 | 121461 | data\http-check-1798613905078126900\12.json
POST | cases/08dfba050f864f9bb15820a80a5ece38/notes | 200 | 7.04 | 218 | data\http-check-1798613905078126900\13.json
PATCH | cases/08dfba050f864f9bb15820a80a5ece38 | 200 | 7.12 | 223 | data\http-check-1798613905078126900\14.json
POST | alerts/2146/reviews | 200 | 186.08 | 222 | data\http-check-1798613905078126900\15.json
POST | cases/08dfba050f864f9bb15820a80a5ece38/decisions | 200 | 6.45 | 250 | data\http-check-1798613905078126900\16.json
POST | investigations/patterns | 200 | 73.28 | 7878 | data\http-check-1798613905078126900\17.json
POST | traces | 200 | 73.19 | 9792 | data\http-check-1798613905078126900\18.json
POST | scenarios/3/start | 200 | 5.61 | 223 | data\http-check-1798613905078126900\19.json
POST | replays/0a37059dd7214732b70b0c0add345647 | 200 | 7.41 | 1806 | data\http-check-1798613905078126900\20.json
POST | scenarios/4/start | 200 | 7.53 | 223 | data\http-check-1798613905078126900\21.json
POST | replays/55c75b2a3bc24ef5ba16b9edd4512bd7 | 200 | 23.06 | 62185 | data\http-check-1798613905078126900\22.json
GET | cases/08dfba050f864f9bb15820a80a5ece38/export | 200 | 26.33 | 122767 | data\http-check-1798613905078126900\23.json
GET | alerts/2146 | 200 | 179.72 | 472 | data\http-check-1798613905078126900\24.json

Elapsed 3.21 seconds. Combined server and client peak 326.4 MiB.

~~~json
{
  "demo_patterns": [
    "fan_out",
    "split",
    "pass_through",
    "pass_through",
    "pass_through",
    "fan_in",
    "merge"
  ],
  "demo_terminal": "12000",
  "overview": {
    "transactions": 9504852,
    "alerts": 10351
  },
  "alert": {
    "id": 2146,
    "src": "1009483043",
    "dst": "4223008197",
    "ts": 1665143593,
    "amount": 3720.32,
    "currency": "Pakistani rupee",
    "received": "UK pounds",
    "channel": "Cross-border",
    "provenance": "benchmark",
    "risk_score": 98.64393472671509,
    "alert": true,
    "tier": "high",
    "model_version": "ctgi-v1-CTGI",
    "partition_name": "in-sample",
    "review": "Pending Review"
  },
  "expanded_edges": 100,
  "patterns": 0,
  "trace": {
    "reported": "3720.32",
    "currency": "Pakistani rupee",
    "terminal_amount": "0",
    "unresolved": "3720.32",
    "limited": true
  },
  "explanation_score": 98.64393472671509,
  "case_id": "08dfba050f864f9bb15820a80a5ece38",
  "status": "Under Review",
  "controls": [
    {
      "dataset": "case3",
      "events": 2,
      "candidate": false
    },
    {
      "dataset": "case4",
      "events": 120,
      "candidate": false
    }
  ]
}
~~~