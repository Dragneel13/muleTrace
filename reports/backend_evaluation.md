# Loopback verification

Two Uvicorn lifecycles with the SQLAlchemy pool disposed between them. Synthetic data only.

Method | Path | Status | ms | Bytes | Local response
--- | --- | --- | --- | --- | ---
GET | readiness | 200 | 682.39 | 77 | data\http-responses\00.json
GET | dashboard | 200 | 3174.47 | 21630 | data\http-responses\01.json
GET | alerts?limit=1&ascending=true | 200 | 4750.66 | 429 | data\http-responses\02.json
GET | alerts/2146 | 200 | 1002.37 | 472 | data\http-responses\03.json
GET | accounts/1009483043 | 200 | 386.09 | 57846 | data\http-responses\04.json
POST | investigations/network | 200 | 647.37 | 26381 | data\http-responses\05.json
POST | investigations/expand | 200 | 553.86 | 47687 | data\http-responses\06.json
POST | investigations/patterns | 200 | 537.9 | 47657 | data\http-responses\07.json
POST | traces | 200 | 1246.73 | 69932 | data\http-responses\08.json
GET | transactions/2146/explanation | 200 | 704.95 | 1506 | data\http-responses\09.json
POST | cases | 200 | 1001.64 | 215 | data\http-responses\10.json
POST | cases/04a79555756346e78e79c48adf4ab3d6/entities | 200 | 75.77 | 50586 | data\http-responses\11.json
POST | cases/04a79555756346e78e79c48adf4ab3d6/entities | 200 | 74.15 | 121466 | data\http-responses\12.json
POST | cases/04a79555756346e78e79c48adf4ab3d6/notes | 200 | 26.16 | 218 | data\http-responses\13.json
PATCH | cases/04a79555756346e78e79c48adf4ab3d6 | 200 | 31.15 | 223 | data\http-responses\14.json
POST | alerts/2146/reviews | 200 | 1005.13 | 222 | data\http-responses\15.json
POST | cases/04a79555756346e78e79c48adf4ab3d6/decisions | 200 | 26.87 | 250 | data\http-responses\16.json
POST | investigations/patterns | 200 | 440.58 | 7878 | data\http-responses\17.json
POST | traces | 200 | 454.24 | 9792 | data\http-responses\18.json
POST | scenarios/3/start | 200 | 23.93 | 223 | data\http-responses\19.json
POST | replays/246fd0d570414b2bb4ee554fa585cac5 | 200 | 31.41 | 1806 | data\http-responses\20.json
POST | scenarios/4/start | 200 | 25.22 | 223 | data\http-responses\21.json
POST | replays/e4abf6cd6d2e4d15a73153bbf2546d9e | 200 | 129.6 | 62185 | data\http-responses\22.json
GET | cases/04a79555756346e78e79c48adf4ab3d6/export | 200 | 56.26 | 122772 | data\http-responses\23.json
GET | alerts/2146 | 200 | 992.2 | 472 | data\http-responses\24.json

Elapsed 22.09 seconds. Combined server and client peak 322.9 MiB.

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
    "review": "Needs Investigation"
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
  "case_id": "04a79555756346e78e79c48adf4ab3d6",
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