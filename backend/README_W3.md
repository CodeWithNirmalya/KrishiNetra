# KrishiNetra W3 v2 - Cluster + Risk (matches the project README)

Folders map to the README layout: backend/outbreak (DBSCAN, lifecycle, simulator, push), backend/risk (Open-Meteo + rules).

## Run (no database server needed)
    cd backend
    python -m unittest discover -s tests -v        # 17 tests
    python demo.py                                  # full A/B/C demo: cluster -> officer confirm -> push -> alerts -> risk

## Endpoints W3 provides (backend/api.py, include in W2's app under /api/v1)
GET /alerts?cell=  |  GET /risk?crop=&cell=  |  GET /clusters?status=pending
POST /clusters/{id}/verify  |  POST /clusters/run

## Rules implemented from the README
- 5 km / 7 days / 3 cases (demo: set W3_DEMO_MODE=1 -> 2 cases, 2 farmers); needs DISTINCT farmers
- Pending -> Confirmed (alert + Web Push to farmers inside radius) / Dismissed (archived, never recreated)
- Push only after officer confirms; far farmer gets nothing
- Simulated data always labelled [SIMULATED]; no consent = never clustered
- Risk = Low / Medium / High from forecast + nearby confirmed clusters

## Storage
W3 ships with its own default storage: backend/outbreak/sqlite_repo.py (SQLite, tables detections / clusters / alerts / push_subscriptions).
When W2's PostgreSQL schema is final, add a PostgresRepository with the same methods (outbreak/repository.py); nothing else changes.

## Still open (depends on others)
1. W2: real schema -> PostgresRepository (sql/w3_tables_proposal.sql = tables W3 needs)
2. W2/W4: agree grid-cell format (backend/outbreak/grid.py is the ONLY place to change)
3. Risk thresholds: fill `source` in risk/rules.py with published agronomy references
4. api.py needs fastapi to run (not tested here); scheduler needs APScheduler
