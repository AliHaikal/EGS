# Deploying EGS (production)

One machine, one command. Traffic path:

```
Internet ──HTTPS──> Caddy (web) ──> gunicorn + uvicorn workers (backend: REST + WebSockets)
                                         ├── PostgreSQL 16 (db)
                                         └── Redis 7 (WebSocket fan-out + Celery broker)
                     Celery worker + ONE Celery beat (notification retries, live-stream refresh)
```

Files: `docker-compose.prod.yml`, `backend/Dockerfile.prod`, `frontend/Dockerfile.prod`, `frontend/Caddyfile`, `.env.prod.example`, `scripts/backup.sh`, `scripts/restore.sh`.

## 1. Server requirements
- Linux VPS (2 vCPU / 4 GB RAM is enough for a campus event), Docker Engine + Docker Compose v2.
- A domain name pointing (A record) to the server. Ports **80 and 443** open (80 is needed for the certificate challenge).

## 2. First deployment
```bash
git clone https://github.com/AliHaikal/egs.git /opt/egs && cd /opt/egs
cp .env.prod.example .env.prod
nano .env.prod        # set DOMAIN, SECRET_KEY, POSTGRES_PASSWORD, ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS, CORS_ALLOWED_ORIGINS
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```
What happens: database and Redis start → a one-shot `migrate` job applies migrations and collects static files → backend, Celery worker, Celery beat and Caddy start. Caddy gets a Let's Encrypt certificate automatically for `DOMAIN`. The app refuses to start with a missing/default `SECRET_KEY`.

Create the first admin:
```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod exec backend python manage.py create_admin --username <NAME> --email <EMAIL> --full-name "<FULL NAME>"
```
It asks for the password twice (hidden). There is only one admin: running it again replaces any other admin, and the site cannot create or promote another one. Then open `https://<DOMAIN>`.

Check health: `docker compose -f docker-compose.prod.yml --env-file .env.prod ps` (all `healthy`/`running`), `curl https://<DOMAIN>/api/health/`.

## 3. Scaling to many users (NFR: 10,000 concurrent users)
- **Workers:** `WEB_CONCURRENCY` in `.env.prod` = number of ASGI worker processes (about 2 × CPU cores + 1). WebSockets work across all workers because Redis relays the messages.
- **More machines:** run extra `backend` containers (`docker compose ... up -d --scale backend=3`) behind the same Caddy, or put a cloud load balancer in front. Keep exactly **one** `celery_beat`.
- **Database connections:** each process keeps a small connection pool (`DB_POOL_MAX`, default 10). Keep (backend workers + Celery processes) × `DB_POOL_MAX` below PostgreSQL `max_connections` (200 in the compose file). Without the pool the server returned HTTP 500 "too many clients" from about 200 concurrent clients (found in the Phase 8 load test, see `docs/LOAD_TEST.md`).
- **Database (bigger):** add PgBouncer or a managed PostgreSQL when connections become the limit; add read replicas only if profiling shows read pressure.
- **Honest status:** load-tested on a 2-CPU sandbox (see `docs/LOAD_TEST.md`): no errors up to 1,000 concurrent clients, but only about 125 requests/s because the load generator shared the 2 CPUs. 10,000 concurrent users has **not** been demonstrated; repeat `scripts/loadtest.py` on your real server. Most traffic is read-only (brackets, leaderboards) and a good candidate for caching if needed.

## 4. Backups
```bash
./scripts/backup.sh                       # writes backups/egs-<time>.dump, keeps the last 14
crontab -e   →   0 2 * * * cd /opt/egs && ./scripts/backup.sh >> backups/backup.log 2>&1
./scripts/restore.sh backups/egs-20260101-020000.dump    # replaces current data
```
Copy `backups/` off the server regularly (another machine or cloud bucket). Test a restore once on a spare machine; an untested backup is only a hope. Redis holds no permanent data (queue and sockets only).

## 5. Updating
```bash
cd /opt/egs && git pull
./scripts/backup.sh
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```
Migrations run automatically before the new workers start. Rollback: `git checkout <old-commit>`, rebuild, and `restore.sh` if a migration changed data.

## 6. Security checklist
- `.env.prod` is git-ignored; never commit it. Use a long random `SECRET_KEY` and database password.
- HTTPS is enforced (HSTS, secure cookies, HTTP→HTTPS redirect; the health probe is exempt). `python manage.py check --deploy` reports no issues with these settings.
- Only Caddy publishes ports; PostgreSQL and Redis are reachable only inside the Docker network.
- Real YouTube/Twitch live detection needs `YOUTUBE_API_KEY` / `TWITCH_CLIENT_ID` + `TWITCH_CLIENT_SECRET`; without keys organizers use the manual live switch (`STREAMING_ALLOW_MOCK=True`).
- Email (password reset OTP) needs real SMTP settings in `.env.prod`.

## 7. Troubleshooting
| Symptom | Check |
|---|---|
| Browser shows certificate error | DNS not pointing to the server yet, or port 80/443 blocked: `docker compose ... logs web` |
| 400 "Bad Request (400)" | Host missing from `ALLOWED_HOSTS` |
| Admin login: CSRF failed | Set `CSRF_TRUSTED_ORIGINS=https://<DOMAIN>` |
| No live updates / bell stays offline | `docker compose ... logs backend`; check Redis is healthy; WebSocket path is `/ws/` |
| Notifications stay FAILED | Celery worker not running: `docker compose ... logs celery_worker` |

## 8. Tested here
The compose file passes `docker compose config`. The backend was run for real with production settings (gunicorn + 4 uvicorn workers, PostgreSQL, Redis): HTTPS headers, redirect and health exemption correct, and live WebSocket messages reached clients connected to different workers. The Docker images themselves and the Caddy certificate step could not be built in the development sandbox (no Docker daemon), so do a first trial run (`DOMAIN=localhost`) before the demo.

## Uploaded pictures (past events archive)

Pictures live in the `media_files` Docker volume, mounted read-write in `backend` (`/app/media`) and read-only in `web` (`/srv/media`). Caddy serves them at `/media/`. `scripts/backup.sh` writes `backups/egs-media-<time>.tar.gz` next to each database dump. To restore pictures: `docker compose -f docker-compose.prod.yml exec -T backend tar -xzf - -C /app < backups/egs-media-<time>.tar.gz`.
