# Loopback verification

Two Uvicorn lifecycles with the SQLAlchemy pool disposed between them. Synthetic data only.

Method | Path | Status | ms | Bytes | Local response
--- | --- | --- | --- | --- | ---
GET | readiness | 200 | 304.37 | 130 | data\http-check-1798625516506042200\00.json
GET | dashboard | 200 | 31.57 | 21627 | data\http-check-1798625516506042200\01.json
GET | alerts?limit=1&ascending=true | 200 | 187.93 | 424 | data\http-check-1798625516506042200\02.json
GET | alerts/2146 | 200 | 778.6 | 467 | data\http-check-1798625516506042200\03.json
GET | accounts/1009483043 | 200 | 169.37 | 57846 | data\http-check-1798625516506042200\04.json
POST | investigations/network | 200 | 259.46 | 26381 | data\http-check-1798625516506042200\05.json
POST | investigations/expand | 200 | 252.3 | 47687 | data\http-check-1798625516506042200\06.json
POST | investigations/patterns | 200 | 237.85 | 47657 | data\http-check-1798625516506042200\07.json
POST | traces | 200 | 518.34 | 69932 | data\http-check-1798625516506042200\08.json
GET | transactions/2146/explanation | 200 | 319.45 | 1506 | data\http-check-1798625516506042200\09.json
POST | cases | 200 | 444.54 | 215 | data\http-check-1798625516506042200\10.json
POST | cases/b0df839cd15e4e33b6c1e31b1e9a32ed/entities | 200 | 40.4 | 50581 | data\http-check-1798625516506042200\11.json
POST | cases/b0df839cd15e4e33b6c1e31b1e9a32ed/entities | 200 | 36.01 | 121461 | data\http-check-1798625516506042200\12.json
POST | cases/b0df839cd15e4e33b6c1e31b1e9a32ed/notes | 200 | 11.83 | 218 | data\http-check-1798625516506042200\13.json
PATCH | cases/b0df839cd15e4e33b6c1e31b1e9a32ed | 200 | 13.67 | 223 | data\http-check-1798625516506042200\14.json
POST | alerts/2146/reviews | 200 | 436.03 | 222 | data\http-check-1798625516506042200\15.json
POST | cases/b0df839cd15e4e33b6c1e31b1e9a32ed/decisions | 200 | 14.1 | 250 | data\http-check-1798625516506042200\16.json
POST | investigations/patterns | 200 | 76.07 | 7878 | data\http-check-1798625516506042200\17.json
POST | traces | 200 | 66.75 | 9792 | data\http-check-1798625516506042200\18.json
POST | scenarios/3/start | 200 | 13.06 | 223 | data\http-check-1798625516506042200\19.json
POST | replays/5e6d1cf436ee4c78a4d3b2c4ab064d66 | 200 | 14.75 | 1806 | data\http-check-1798625516506042200\20.json
POST | scenarios/4/start | 200 | 12.7 | 222 | data\http-check-1798625516506042200\21.json
POST | replays/1058f4b7eaa34957b2005d90d2474995 | 200 | 53.84 | 62185 | data\http-check-1798625516506042200\22.json
GET | cases/b0df839cd15e4e33b6c1e31b1e9a32ed/export | 200 | 22.93 | 122767 | data\http-check-1798625516506042200\23.json
GET | alerts/2146 | 200 | 403.43 | 472 | data\http-check-1798625516506042200\24.json

Elapsed 6.36 seconds. Combined server and client peak 322.0 MiB.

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
  "case_id": "b0df839cd15e4e33b6c1e31b1e9a32ed",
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