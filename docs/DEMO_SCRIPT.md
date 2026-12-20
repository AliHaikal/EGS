# Viva demo script (about 12 minutes)

## Prepare (once)
```powershell
cd backend
$env:USE_SQLITE="True"
python manage.py migrate
python manage.py seed_demo --reset      # fills the system; all passwords: Demo@12345
python manage.py runserver              # terminal 1 (for live sockets use: daphne config.asgi:application)
cd ..\frontend; npm run dev             # terminal 2  -> http://localhost:5173
```
Use `USE_INMEMORY_CHANNELS=True` in `.env` if Redis is not running. Open two browser windows (organizer + player) side by side.

## Accounts
| Role | Username | Notes |
|---|---|---|
| Admin | the real admin you created with `create_admin` | stats, users, reports |
| Organizer | `demo_organizer` | owns "FUUAST Open" (finished) and "Islamabad Esports Cup" (ongoing) |
| Organizer 2 | `demo_organizer2` | Valorant round robin, Free Fire (open), cancelled one |
| Player | `demo_p01` | captain of Rawalpindi Raiders |
| Viewer | `demo_viewer` | read only |

## Story
1. **Viewer (no login):** home → tournaments list, filter by game/status. Open *FUUAST Open* (completed): bracket, final standings, prize payout 50/30/20, leaderboard.
2. **Live feel:** window A = `demo_organizer`, window B = anyone on *Islamabad Esports Cup* → Streams tab shows the **LIVE** Twitch link. In A open the live match, submit the result; B updates without refresh (WebSocket) and `demo_p01`'s bell shows a notification.
3. **Player:** `demo_p01` → dashboard, profile (contact hidden from others), team *Rawalpindi Raiders*, register for *Free Fire Rookie League* (open). Show the 404/403 behaviour: a player cannot open organizer pages.
4. **Organizer:** create a tournament (form validation), set prize percentages (must total 100), close registration, generate bracket, schedule a match.
5. **Admin:** Overview cards/charts, Users (disable/enable), Players table, Reports (the open dispute on the Cup).
6. **Help:** the first-login tour and Help page (SRS 3.6).
7. **Engineering talking points:** 262 automated tests, access-matrix test over every route/role, query-budget tests, SRS traceability matrix, decisions log (46+ entries), HTTPS-ready deployment (`docs/DEPLOYMENT.md`).

## Likely questions
- *Why Redis?* WebSocket messages must reach clients on any worker; Celery needs a broker.
- *What if a notification push fails?* Stored first, marked FAILED, retried 3× with back-off; inbox still shows it.
- *Is YouTube/Twitch live detection real?* Real API checks run when keys are set (unit-tested with mocked HTTP); without keys there is a manual switch. Not verified against the live APIs.
- *10,000 users?* Designed for it (stateless workers, Redis, Postgres) but only a single-process load test was run; see DEPLOYMENT §3.
