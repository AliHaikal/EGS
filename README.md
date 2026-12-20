# Esport Gaming System (EGS)

**FUUAST BS Computer Science Final Year Project (Session 2023–2027)**  
A web platform to digitalize esports tournaments for the Pakistani gaming community (PUBG Mobile, Free Fire, Valorant, COD Mobile): registration, teams, automated brackets, live match updates, leaderboards, YouTube/Twitch/Streamlabs live streams, prize pools, and real-time notifications.

## Project Structure

```text
.
├── backend/
│   ├── config/          # Django settings (base, dev, prod), ASGI, Celery
│   ├── apps/
│   │   ├── accounts/    # Auth, JWT, RBAC, User Management (SRS-01..35)
│   │   ├── players/     # Player profiles & stats (SRS-52..61)
│   │   ├── teams/       # Teams, invites, rosters (SRS-62..73)
│   │   ├── tournaments/ # Tournament lifecycle & registration (SRS-36..51)
│   │   ├── matches/     # Bracket generation & match results (SRS-74..86)
│   │   ├── leaderboard/ # Tournament & global rankings (SRS-87..93)
│   │   ├── streaming/   # YouTube/Twitch/Streamlabs & live polling (SRS-94..104)
│   │   ├── prizes/      # Prize rules & auto distribution (SRS-105..112)
│   │   └── notifications/# WebSocket notifications, retries & DisputeReports (SRS-113..120)
│   ├── manage.py
│   ├── requirements.txt / requirements-prod.txt
│   └── Dockerfile / Dockerfile.prod
├── frontend/
│   ├── src/
│   ├── package.json
│   └── Dockerfile / Dockerfile.prod / Caddyfile
├── docs/
│   ├── EGS_FYP_Proposal.docx
│   ├── EGS_SRS and Use Case (1).docx
│   ├── DECISIONS.md
│   ├── ER.md
│   ├── API.md
│   ├── TRACEABILITY.md
│   ├── USER_MANUAL.md
│   ├── DEPLOYMENT.md
│   ├── DEMO_SCRIPT.md
│   └── LOAD_TEST.md
├── scripts/             # backup.sh, restore.sh, loadtest.py
├── docker-compose.yml   # development
├── docker-compose.prod.yml  # production (HTTPS, several workers)
├── .env.example
└── .env.prod.example
```

## Quick Start

### Option A: Local Development (Windows PowerShell, no Docker required)

1. **Create `.env` from `.env.example`** (set `USE_SQLITE=True` if you don't have a local PostgreSQL server running):
   ```powershell
   Copy-Item .env.example .env
   ```
2. **Backend setup & tests:**
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   $env:USE_SQLITE="True"
   python manage.py migrate
   pytest
   python manage.py runserver
   ```
3. **Frontend setup:**
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

### Option B: Docker Compose (PostgreSQL + Redis + Daphne + Celery + Frontend)

```powershell
Copy-Item .env.example .env
docker compose up --build
```

### Demo data (viva / presentations)

```powershell
cd backend
python manage.py seed_demo --reset     # 28 accounts, 6 teams, 6 tournaments in every state
```
All demo accounts use the password `Demo@12345` (`demo_organizer`, `demo_p01`, `demo_viewer`, ...). There is no demo admin: create the real one with `python manage.py create_admin --username NAME --email EMAIL` (`scripts/dev.ps1` asks for it on first run). See `docs/DEMO_SCRIPT.md`. The command refuses to run when `DEBUG=False`.

### Production

See `docs/DEPLOYMENT.md` (`docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build`, HTTPS, workers, backups).

## Build Status

| Phase | Scope | Status |
|---|---|---|
| 1 Inception | Docs, ER, Docker, skeleton | Done |
| 2 Foundation | Auth, JWT, RBAC, user management (SRS-01..35) | Done |
| 3 Core | Players, teams, tournaments (SRS-36..73) | Done |
| 4 Competition | Brackets, matches, leaderboard, prizes (SRS-74..93, 105..112) | Done |
| 5 Live | WebSockets, streaming, notifications (SRS-94..104, 113..120) | Done (YouTube/Twitch API checks need keys; tested with mocked HTTP) |
| 6 Polish | Admin dashboard, players table, help tooltips, onboarding tour, user manual (`docs/USER_MANUAL.md`), query-budget and load checks | Done |
| 7 Transition | Demo data command, production deployment (`docs/DEPLOYMENT.md`), backups, viva script, final test pass | Done |
| 8 Hardening | Load test (`docs/LOAD_TEST.md`), DB connection pool (fixed HTTP 500 under load), clean history | Done |
| 9 Past events archive | Real results from partner organizations: placings, awards, picture uploads, bulk importer (`import_archive`, data in `data/archive/`) | Done |

Run the backend tests with `cd backend && pytest` (322 tests; tests also run on PostgreSQL with `USE_SQLITE=False`).
See `docs/TRACEABILITY.md` for the SRS-to-code map.
