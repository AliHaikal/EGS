# Load test (Phase 8)

**Setup:** 2-CPU / 8 GB sandbox, PostgreSQL 16 + Redis, production settings, gunicorn with uvicorn workers. The load generator (`scripts/loadtest.py`, async Python) ran on the same machine, so numbers are pessimistic. Data: `seed_demo`. Traffic: read-only mix (tournament list/detail, two brackets, leaderboard, prizes, health). 12 s per row.

## Finding: HTTP 500 under load (fixed)
| Config | Concurrent clients | Req/s | p95 | Errors |
|---|---|---|---|---|
| 1 worker, no pool | 50 / 200 / 500 | 74 / 71 / 81 | 0.9 s / 3.5 s / 16.7 s | 0 / 16% / 44% HTTP 500 |
| 4 workers, no pool | 50 / 200 / 500 | 101 / 108 / 141 | 1.6 s / 4.9 s / 6.1 s | 0 / 17% / 49% HTTP 500 |
| 4 workers, `CONN_MAX_AGE` | 50 .. 1000 | ~200 | 1.1 s .. 7.5 s | 57% .. 79% HTTP 500 (worse) |
| **4 workers, psycopg 3 pool (final)** | **50 / 200 / 500 / 1000** | **128 / 123 / 127 / 107** | **0.9 s / 3.3 s / 6.7 s / 16 s** | **0 errors** |

Cause: under ASGI every request got its own PostgreSQL connection, so PostgreSQL answered "sorry, too many clients already". `CONN_MAX_AGE` made it worse (connections stayed open in finished threads). Fix: Django's built-in psycopg 3 connection pool (`DB_POOL_MAX` per process).

## What the numbers mean
- Correctness under load: no failed requests up to 1,000 simultaneous clients.
- Speed: about 125 requests/s on 2 shared CPUs; at 50 clients p95 is 0.9 s (SRS target 2-3 s). At 200+ clients latency rises because the CPUs are saturated, not because of errors. More CPU cores and more `WEB_CONCURRENCY` scale it roughly linearly; caching public reads (leaderboard, brackets) is the next step.
- **Not shown:** 10,000 concurrent users. Run the script against the real server (and a separate load-generator machine) to measure it.

Reproduce: `python manage.py seed_demo --reset`, start the server, `python scripts/loadtest.py http://HOST:PORT 200 15`.
