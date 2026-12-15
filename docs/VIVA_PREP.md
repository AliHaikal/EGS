# Viva preparation (Phase 9)

Short answers you can say out loud, with where to show it in the code. Full reasoning is in `docs/DECISIONS.md` (numbers in brackets). Be honest about the limits in the last section; examiners respect that.

## 1. The project in 30 seconds
EGS digitalizes esports tournaments for Pakistani gamers (PUBG Mobile, Free Fire, Valorant, COD Mobile). Players and teams register, organizers run single/double elimination or round robin, brackets and leaderboards update live, YouTube/Twitch streams are linked, prize pools are split automatically, and everyone gets real-time notifications. Stack: Django REST Framework, PostgreSQL, React, WebSockets (Channels + Redis), Celery. Built with RUP in phases.

## 2. Architecture questions
| Question | Answer | Show |
|---|---|---|
| Why Django REST + React? | Clear API boundary, strong auth/ORM, SPA for live UI. | `backend/apps/*`, `frontend/src` |
| Why PostgreSQL? | Transactions and row locks (`select_for_update`) for slots, constraints, concurrency. | `tournaments/services.py` [17] |
| Why Redis? | WebSocket messages must reach clients on any worker; Celery broker. | `notifications/realtime.py`, `docs/DEPLOYMENT.md` |
| Why a services layer? | Business rules live in one tested place, views stay thin. | `matches/services.py` |
| RUP vs Scrum? | Requirements were fixed in the SRS, so phased RUP fits; 9 phases, each pushed and tested. | README build table |

## 3. Security questions
- **Passwords:** bcrypt via Django's `BCryptSHA256PasswordHasher`; min 8 chars with letters and numbers, not common [2].
- **Auth:** JWT access + refresh; logout blacklists the refresh token; blocked users are rejected immediately.
- **Brute force:** login 10/min, forgot-password 5/hour, register 30/hour, reports 20/hour (DRF scoped throttles) [12].
- **RBAC:** ADMIN / ORGANIZER / PLAYER / VIEWER. `test_access_matrix.py` sweeps every route x role x method and fails if any route is more open than intended.
- **Privacy:** player email/contact hidden from everyone except owner, admin, organizer.
- **WebSockets:** private channel needs the JWT; origin validated against `ALLOWED_HOSTS`.
- **HTTPS:** enforced in production (HSTS, secure cookies); app refuses to start with a default secret key.
- Known trade-off: anyone can self-register as ORGANIZER (fast onboarding) [14].

## 4. Tournament logic questions
- **Byes:** SE/DE are padded to a power of two; top seeds get byes. Round robin uses the circle method with a dummy slot for odd counts [6].
- **Double elimination:** winners + losers bracket, single grand final. Minimum entries: SE/RR 2, DE 3. Code: `matches/bracketing.py` (pure functions, unit-tested).
- **Seeding:** RANDOM or RANKED (by global rank).
- **Points:** win = 3, placement bonus 20/12/6 for the top three.
- **Prizes:** percentages must total exactly 100.00; rounding remainder goes to 1st; results are final once completed [9].
- **Two people taking the last slot?** Registration locks the tournament row, so only one succeeds [17].
- **Scheduling clashes:** a team/player cannot be in two overlapping matches (SRS-80) [6].

## 5. Real-time questions
- Notification is **stored first**, then pushed after the DB commit (`transaction.on_commit`). If the push fails it is marked FAILED and Celery retries 3 times with back-off; the inbox still shows it.
- Tournament pages join a public group `tournament_<id>`; the server only says *what changed* (`bracket`, `standings`, ...) and the page refetches, so permissions stay in the REST layer.
- Streams: URL parsing accepts only https and exact YouTube/Twitch/Streamlabs hosts. Real live checks run only when API keys exist (polled every 60 s by Celery beat, quota-safe); otherwise organizers use a manual "mark live" switch [8].

## 6. Testing and quality
- **262 automated tests**, passing on PostgreSQL and SQLite.
- Access-matrix sweep, privacy tests, throttle tests, query-budget tests (found and fixed an N+1 on the player list).
- Browser end-to-end runs (Playwright) for full tournament flow, live updates, tour, admin overview.
- `docs/TRACEABILITY.md` maps SRS-01..120 to code and tests; only SRS-97/98 are "Partial".
- Phase 8 load test found a real bug (HTTP 500 above ~200 users, DB connections exhausted) and fixed it with a connection pool [52].

## 7. Be upfront about these limits
1. 10,000 concurrent users is a design target, not measured. Measured: no errors up to 1,000 clients on a shared 2-CPU box, about 125 req/s (`docs/LOAD_TEST.md`).
2. YouTube/Twitch real API checks are tested with mocked HTTP only.
3. The production Docker images and HTTPS certificate step were not built in the dev sandbox; the stack was validated by running the same server stack natively.
4. Open organizer sign-up is a deliberate trade-off.

## 8. Practice: tricky questions
1. *A match result was entered wrongly. What now?* Results are final by design [9] to protect prize payouts; correction is an admin/dispute flow (DisputeReport), not a silent edit. (Say this is a known policy choice.)
2. *What if Redis goes down?* Notifications are already stored; they show in the inbox, live push resumes when Redis returns; pages also refetch on a timer.
3. *How would you scale it?* More workers (`WEB_CONCURRENCY`), more backend containers behind Caddy, PgBouncer, cache public reads.
4. *How do you stop a user changing someone else's team?* Object-level checks in the service layer (captain-only), verified by the access-matrix tests.
5. *What did Antigravity vs your own work cover?* Be honest: Phases 1-2 skeleton came from earlier tooling; Phases 2 fixes through 9 were built and tested in this project history. Know the code you present.
