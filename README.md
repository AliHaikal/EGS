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
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   ├── package.json
│   └── Dockerfile
├── docs/
│   ├── EGS_FYP_Proposal.docx
│   ├── EGS_SRS and Use Case (1).docx
│   ├── DECISIONS.md
│   ├── ER.md
│   ├── API.md
│   └── TRACEABILITY.md
├── docker-compose.yml
└── .env.example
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

## Build Status

| Phase | Scope | Status |
|---|---|---|
| 1 Inception | Docs, ER, Docker, skeleton | Done |
| 2 Foundation | Auth, JWT, RBAC, user management (SRS-01..35) | Done |
| 3 Core | Players, teams, tournaments (SRS-36..73) | Done (notifications are a stub until Phase 5) |
| 4 Competition | Brackets, matches, leaderboard, prizes (SRS-74..93, 105..112) | Done (standings poll every 10 s; push comes in Phase 5) |
| 5 Live | WebSockets, streaming, notifications | Planned |
| 6-7 | Admin polish, onboarding, final tests | Planned |

Run the backend tests with `cd backend && pytest` (about 200 tests at the end of Phase 4).
See `docs/TRACEABILITY.md` for the SRS-to-code map.
