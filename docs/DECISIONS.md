# EGS Architecture & Requirements Decisions (`DECISIONS.md`)

This document records conflicts between the Project Proposal (`EGS_FYP_Proposal.docx`) and the Software Requirements Specification (`EGS_SRS and Use Case (1).docx`), as well as design resolutions for ambiguities encountered during Inception.

> **Authority Rule:** The SRS (`SRS-01..SRS-120`, `UC-01..UC-26`) is the authoritative source of truth.

---

## 1. Conflicts Between Proposal and SRS

| # | Topic | Proposal (`EGS_FYP_Proposal.docx`) | SRS (`EGS_SRS and Use Case (1).docx`) | Decision |
|---|---|---|---|---|
| 1 | **Process Model** | Agile — Scrum (5 phases) | Rational Unified Process (RUP): Inception, Elaboration, Construction, Transition (Section 1.4, 3.5) | Follow **RUP** with phase gates as specified in the SRS. |
| 2 | **Tournament Formats** | Lists 4 formats: Single Elimination, Double Elimination, Round Robin, and **League Format** | Lists 3 formats: **Single Elimination, Double Elimination, Round Robin** (SRS-36, SRS-75) | Implement the 3 SRS formats (`SINGLE_ELIMINATION`, `DOUBLE_ELIMINATION`, `ROUND_ROBIN`). League mode is deferred unless explicitly requested. |
| 3 | **Community Module (Chat, Forums, Social Sharing)** | Module 8 includes match live chat, discussion forums, comments, and social sharing | **0 SRS requirements** and **0 Use Cases** for chat, forums, comments, or social sharing | **Deferred / Out of core SRS scope** to avoid inventing unverified features; can be added later if requested. |
| 4 | **Prize Pool Management** | Listed under *Future Enhancements* | Core functional module **2.9 Prize Pool Management** (SRS-105..112, UC-22, UC-23) | **Implemented in full** per SRS. |
| 5 | **Analytics & Metrics** | Mentions K/D ratio, interactive trend charts, downloadable reports | Specifies `win/loss record`, `rank`, `total points`, and `match history` (SRS-56, SRS-87..93) | Implement SRS metrics (`wins`, `losses`, `points`, `rank`, `match_history`) as primary fields; UI charts can visualize those SRS metrics without inventing unsupported game-server K/D telemetry. |
| 6 | **Viewer Authentication** | Viewer follows matches/streams | NFR 3.1 says "authenticate before accessing any features", while SRS-41, 49, 70, 77, 85, 90, 101, 109, 111 & UC-21 explicitly state **Viewers (including unauthenticated)** can view tournaments, teams, brackets, matches, leaderboards, prize breakdowns, and live streams | Allow **unauthenticated read-only access** to public tournament, team, bracket, match, leaderboard, prize breakdown, and stream pages (`AllowAny` GET); require JWT authentication + RBAC for all mutations, dashboards, profiles, and notifications. |
| 7 | **Tech Stack Variants** | Mentions "Django / Flask", "PostgreSQL / MySQL", "Tailwind / MUI, Redux", "Kubernetes" | SRS 3.5 & project spec lock stack to **Django + DRF, PostgreSQL, React (Vite JS), Channels/Celery/Redis, Docker Compose** | Use the fixed stack (`Django + DRF`, `PostgreSQL`, `Redis`, `Channels`, `Celery`, `React + Vite + React Router + axios`). |

---

## 2. Resolved Ambiguities & Engineering Choices

1. **Workspace Root Layout:**
   - Existing `docs/` resides directly under the project root (`project/`).
   - We organize the repository cleanly at the root with `backend/`, `frontend/`, `docs/`, `docker-compose.yml`, `.env.example`, `.gitignore`, and `README.md` (avoiding a redundant nested `egs/egs/` directory).

2. **Password Hashing & Auth Tokens (SRS-20..35, NFR 3.1):**
   - Use Django's `BCryptSHA256PasswordHasher` (backed by `bcrypt`) as the primary hasher so passwords are stored with bcrypt while remaining native to Django auth.
   - Use `djangorestframework-simplejwt` with `token_blacklist` enabled so `POST /api/auth/logout/` blacklists the refresh token (SRS-34), and a short-lived access token + middleware/check rejects blocked users immediately (`is_blocked` / `status='Blocked'`).
   - Support login via either `username` or `email` (SRS-20).
   - Forgot password (SRS-29..32) generates a 6-digit time-limited OTP + reset token sent via Django email (`console.EmailBackend` in dev, SMTP-ready in prod).

3. **Roles & Public Self-Registration (SRS-01, SRS-52, NFR 3.2):**
   - Roles: `ADMIN`, `ORGANIZER`, `PLAYER`, `VIEWER`.
   - Public registration (`POST /api/auth/register/`) allows creating `PLAYER`, `ORGANIZER`, or `VIEWER` accounts (never `ADMIN`) so new users can onboard in under 5 minutes (NFR 3.2).
   - Admin user management (`POST /api/users/`, etc.) allows `ADMIN` to create, view, update, block/unblock, and list users of any role (SRS-01..19).

4. **Player Profile Auto-Creation & Unique Player ID (SRS-52..61):**
   - Each `PlayerProfile` gets an auto-generated unique `player_code` (e.g., `EGS-P-0001` or short UUID-derived code) on creation (SRS-53).
   - Users registering with role `PLAYER` can either fill player fields during signup or complete/update their profile via `/api/players/`.

5. **Teams & Max Team Size (SRS-62..73):**
   - Team names are unique per `game` (case-insensitive `UniqueConstraint` on `(Lower('name'), 'game')` for active teams, SRS-63).
   - Creator becomes `captain` (`TeamMembership.role = 'CAPTAIN'`).
   - `Tournament.max_team_size` (default `5`, configurable by organizer) is the sole team-size rule and is enforced at team invitation and tournament registration (SRS-69). `Team` does not store its own `max_size` field.

6. **Tournaments, Registration Deadline & Bracket Rules (SRS-36..51, SRS-74..86):**
   - `Tournament` tracks `status` (`UPCOMING`, `ONGOING`, `COMPLETED`, `CANCELLED`), `participant_type` (`TEAM` or `SOLO`), `registration_deadline` (defaults to `start_date` if omitted), `max_participants`, `seeding_mode` (`RANDOM` or `RANKED`), and `prize_pool`.
   - Update endpoint rejects no-op updates where no field value actually changed (SRS-44, matching SRS-10 for users).
   - Bracket generation (`POST /api/tournaments/{id}/generate-bracket/`) validates: registration deadline has passed (with an explicit organizer/admin `force` flag only if needed during live demos, documented in API), minimum 2 participants, and bracket not already generated.
   - Odd participant counts receive **Byes** in Round 1 (power-of-two padding for Single/Double Elimination; Round Robin supports odd counts via standard circle method with a dummy bye slot).
   - Match scheduling checks overlapping `scheduled_at` windows (default 60-minute match slot duration or configurable `duration_minutes`) so the same team/player cannot be scheduled in two concurrent active matches (SRS-80).

7. **Leaderboard & Global Player Ranking (SRS-87..93):**
   - `LeaderboardEntry` stores per-tournament (`tournament`, `team`/`player`, `wins`, `losses`, `points`, `rank`) and is recalculated atomically inside a DB transaction whenever a match result is submitted (`services.recalculate_tournament_leaderboard`).
   - `PlayerProfile` stores `global_rank`, `global_points`, `total_wins`, `total_losses`, recalculated upon tournament completion (SRS-92).
   - Time-period filtering (`7d`, `30d`, `all` or `date_from`/`date_to`) filters completed matches/tournaments dynamically.

8. **Streaming Integration & Quota-Safe Polling (SRS-94..104):**
   - Validate URLs against YouTube (`youtube.com`, `youtu.be`), Twitch (`twitch.tv`), and Streamlabs (`streamlabs.com`).
   - **YouTube Quota Protection:** Always use YouTube Data API v3 `videos.list` with `part=liveStreamingDetails,snippet` (**1 quota unit** per call) — **never** `search.list` (100 quota units). Extract the video ID when linking a YouTube Live URL.
   - **Targeted Polling & Caching (YouTube & Twitch Helix):** Poll only when a linked match/tournament is `LIVE` or within **15 minutes** of its `scheduled_at` / `start_date`, and cache API responses in Redis for at least **30 seconds** (respecting the 30s NFR tolerance while avoiding quota exhaustion).
   - **Mock Mode:** If `YOUTUBE_API_KEY` or `TWITCH_CLIENT_ID`/`TWITCH_CLIENT_SECRET` are blank in `.env`, the polling service falls back to mock metadata/live-status mode (controllable via organizer toggle or deterministic demo flag) so demos work without external keys.
   - Live status changes broadcast over Django Channels (`ws/tournaments/<id>/`) so the `LIVE` badge updates in real time without page refresh (SRS-100).

9. **Prize Pool Rules & Distribution (SRS-105..112):**
   - `PrizePoolRule` entries per tournament must have `sum(percentage) == Decimal('100.00')` before saving (SRS-107).
   - When the final match concludes and the tournament is marked `COMPLETED`, `PrizeAward` records are automatically computed from `total_prize_pool * percentage / 100`, published on the tournament page, visible on winning players' profiles, and winners receive an in-app notification (SRS-108..112, UC-23).

10. **Notifications, Retries & Admin DisputeReports (SRS-113..120):**
    - Notifications are persisted in PostgreSQL (`Notification` table with `is_read`, `delivery_status`, `retry_count`) and pushed via Django Channels (`ws/notifications/`). If WebSocket delivery fails or a Celery task fails, a Celery retry task (`max_retries=3`, exponential backoff) retries delivery (UC-24/25/26).
    - A `DisputeReport` model (`DISPUTE` / `ISSUE` / `FLAGGED_ACCOUNT`, with `reviewed_by` FK to `User`) backs SRS-119 and the Admin moderation dashboard.

11. **Frontend Build Strategy:**
    - `/egs-frontend` was not present in the workspace, and per user instruction we are building the dark-gaming-themed React (Vite) frontend directly inside `/frontend` wired to the live Django REST API and WebSockets (no mock-only frontend copy).

---

## 3. Phase 2 Review Fixes & Phase 3 Choices

12. **Brute-force protection (Phase 2 review):** login is limited to 10/min, forgot-password to 5/hour and reset-password to 10/hour (DRF scoped throttling). A reset OTP is burned after 5 wrong guesses (`PasswordResetOTP.attempts`).
13. **Admin lock-out guard:** an admin cannot change their own role (they already could not block themselves). Production settings refuse to start with a missing or default `SECRET_KEY`.
14. **Open Organizer sign-up (known trade-off):** public registration allows `ORGANIZER` accounts so a new organizer can start in under 5 minutes (NFR 3.2). The risk is that anyone can create tournaments. A future change could add admin approval before an organizer can publish; it is out of the SRS scope.
15. **Player profiles are created by a signal:** every user with role `PLAYER` gets exactly one `PlayerProfile` (`EGS-P-<id>` code, unique by construction). A data migration backfills existing players.
16. **Team size rule in two places, one source of truth:** `Tournament.max_team_size` decides whether a team may register. Because no tournament exists at invitation time, rosters are capped at `MAX_ROSTER_SIZE = 10` (the largest allowed tournament team size).
17. **Registration:** the tournament row is locked (`select_for_update`) while registering so two people cannot take the last slot. Only a team captain can register a team, and the team's game must match the tournament's game. A database check constraint makes every registration either a team or a player, never both.
18. **Notifications are a stub in Phase 3:** `apps/notifications/services.notify()` only logs. Callers already exist (cancel, disband, invitations, registration), so Phase 5 only replaces its body with the database row, WebSocket push and Celery retry.
19. **Viewers and read access:** tournaments, teams and registrations are public read-only. Player profiles and player lists require login (list is Admin/Organizer only).
20. **Technical notes:** `?format=` is a real tournament filter, so DRF's `URL_FORMAT_OVERRIDE` is disabled. The player "game" filter runs in Python because JSON containment differs between SQLite and PostgreSQL. Django is pinned to `>=5.1` for `CheckConstraint(condition=...)`.
21. **Frontend (update to #11):** the UI is built directly in `/frontend` against the live API; the original mock-data demo's layout ideas (tournament cards, status badges, chips) were reused in the new components.

---

## 4. Phase 4 Choices (Competition)

22. **Matches point at registrations:** `Match.participant_a/b/winner` are foreign keys to `TournamentRegistration`, so teams and solo players share one code path (the ER diagram's separate team/player columns are replaced by this).
23. **Bracket shape is computed up front:** `matches/bracketing.py` is pure code (no database). Byes are found by propagating "dead" slots, and matches with no live participant are dropped. Round Robin uses the circle method.
24. **Double Elimination has no bracket reset:** the grand final is one match. It needs at least 3 entries; Single Elimination and Round Robin need at least 2.
25. **Scoring:** a win is 3 points, no draws. Ties on the board break by wins, score difference, seed, then id. Top three finishers also get global bonus points (20 / 12 / 6).
26. **Placements:** in elimination formats placement comes from the stage where an entry was knocked out; the third place is decided by seed (there is no third-place match). In Round Robin placement is the final leaderboard rank.
27. **`force` flag:** generating a bracket before the registration deadline needs an explicit confirmation (`force: true`); the UI asks "Close registration now?".
28. **Results are final:** a submitted result cannot be edited or corrected (SRS has no correction use case). The organizer must be the tournament owner (or Admin) and the tournament `ONGOING`; scores are optional but both-or-none.
29. **Prize rounding:** percentages must sum to exactly 100.00 with places 1..n without gaps. Amounts are rounded down and the leftover cents go to 1st place so the total always equals the pool. Rules lock once the tournament is completed or cancelled. Awards are written once, on completion.
30. **Leaderboard scopes:** with a tournament it shows that tournament's standings ("Standings Pending" until the first result); with no filter it shows the stored global player ranking (only players with points are ranked); with a game or period filter it is an aggregate over matching tournaments (`updated_at` decides the period). Team boards are aggregates by team.
31. **"Real time" until Phase 5:** the standings tab polls every 10 seconds while a tournament is ongoing. WebSocket push replaces polling in Phase 5. Participant notifications stay a logging stub until then.

---

## 5. Phase 5 Choices (Live)

32. **Notifications are rows first, pushes second:** `notify()` stores a `Notification`, then pushes over Channels after the transaction commits (so a rolled-back action sends nothing). If the push fails the row is marked `FAILED` and a Celery task retries it (3 retries, exponential back-off). The inbox always shows the row, so nothing is lost when Redis is down.
33. **Two WebSocket channels:** `ws/notifications/?token=<access JWT>` is private (refused without a valid token). `ws/tournaments/<id>/` is public and only says *what changed* (`bracket`, `standings`, `prizes`, `streams`, `tournament`); the page then refetches through the normal REST API, so permissions stay in one place. The page polls every 10 s only while its socket is down.
34. **Token in the query string:** browsers cannot set headers on a WebSocket. The access token is short-lived (30 min) and the socket reconnects with the latest token; `AllowedHostsOriginValidator` blocks other origins.
35. **Stream links:** only `https` links on YouTube, Twitch and Streamlabs are accepted; hosts are matched exactly, so look-alike domains are rejected. Twitch players need `parent=<site host>`, which the page adds. Streamlabs and YouTube `@handle` links open in a new tab (no reliable embed).
36. **Live status:** with `YOUTUBE_API_KEY` or `TWITCH_CLIENT_ID/SECRET` set, Celery beat checks streams every 60 s and "Check now" does it on demand. Without keys the organizer flips LIVE by hand (`STREAMING_ALLOW_MOCK`). If an API call fails the last known status is kept. The real APIs are covered by mocked-HTTP tests only.
37. **Alerts fire once per change:** "Stream is live" goes to participants when a stream goes from offline to live, not on every check.
38. **Admin alerts by signals:** new users, tournaments and reports notify all active Admins. Reports are DISPUTE, ISSUE or FLAGGED_ACCOUNT; a reviewed report cannot be changed again and the reporter is told the outcome.


---

## 6. Audit Fixes (before Phase 6)

39. **Tests can run on PostgreSQL:** `USE_SQLITE=False` now makes pytest use the real database (before, pytest always forced SQLite). The full suite passes on both PostgreSQL 16 and SQLite.
40. **Player privacy:** a player's email and contact details are only returned to the player, Organizers and Admins; other signed-in users get the public profile only.
41. **Missing objects return 404, not 500:** generating a bracket, registering or submitting a result for an id that does not exist now returns 404. `test_access_matrix.py` calls every API route with every role and method (with and without real objects) and fails on any 5xx or unexpected anonymous access.
42. **More rate limits:** registration (30/hour) and report submission (20/hour), in addition to login and password reset.

---

## 7. Phase 6 Choices (Polish)

43. **Admin overview:** one `GET /api/admin/stats/` call (aggregates only, 25-query cap in tests) powers the overview cards and charts; the page refreshes every 30 s. Charts are plain CSS bars (no chart library).
44. **Help (SRS 3.6):** tooltips are keyboard- and tap-friendly buttons, not hover-only. A role-based welcome tour opens on the first sign-in (remembered per user in the browser) and can be replayed from Help. Guides and FAQ live in `helpContent.js`; the full manual is `docs/USER_MANUAL.md`.
45. **Query budgets:** `test_performance.py` caps queries on the busiest read endpoints. It found and fixed an N+1 (one team query per player) on the player list.
46. **Load test result (one process):** with 3,000 players, 150 tournaments and a 32-entry bracket on PostgreSQL, a single `daphne` process served about 76 requests/s; p95 was 157 ms at 10 concurrent clients and 1.6 s at 100 (target 2-3 s). Reaching 10,000 concurrent users is a deployment matter (several workers behind a proxy, Redis, connection pooling); it was not tested.
47. **Demo data (`seed_demo`):** built on the real services (registration, bracket generation, results, prize rules), so demo brackets and standings are genuine. Idempotent with `--reset`, refuses to run with `DEBUG=False`, skips live socket pushes so it works without Redis. Fixed random seed, so every run produces the same story.
48. **Production topology:** Caddy (automatic HTTPS, serves the React build, proxies `/api`, `/ws`, `/admin`) in front of gunicorn with uvicorn workers (REST and WebSockets in the same processes), PostgreSQL, Redis, one Celery worker and exactly one Celery beat. Same-origin deployment means no CORS needed and the frontend image works on any domain (`VITE_API_BASE_URL=/api`; the socket hook derives `wss://` from the page).
49. **Migrations in a one-shot job:** the `migrate` service runs migrations and `collectstatic` before any worker starts, so several workers never race on migrations.
50. **Backups:** `pg_dump -Fc` via `scripts/backup.sh` (14 dumps kept) and `restore.sh`; Redis is not backed up because it holds no permanent data.
51. **Docs audit:** every real `/api` route is listed in `API.md` (checked with a script against the URL resolver). Only gap found: `/api/health/`, now documented.
52. **Phase 8 load test found a real bug:** from ~200 concurrent clients the API returned 500 because each ASGI request opened a PostgreSQL connection. Fixed with Django's psycopg 3 connection pool (`OPTIONS.pool`, `DB_POOL_MAX` per process); zero errors up to 1,000 clients afterwards. `psycopg2-binary` replaced by `psycopg[binary,pool]`.
53. **`CONN_MAX_AGE` rejected:** under ASGI it left connections open in finished threads and raised the error rate; the process-wide pool is the correct tool.
54. **Load numbers are labelled honestly:** 2 shared CPUs, about 125 req/s; 10,000 concurrent users is a capacity-planning target, not a measured result (`docs/LOAD_TEST.md`).

55. **Theme (black, white, orange):** black is structure (header, hero and tournament title bands, card banners), white is content, orange is the one thing to act on or watch (buttons, active tab, live matches, winners). Orange text on white uses a darker orange (#c2410c) for readable contrast; buttons use black text on orange. Fonts (Barlow, Barlow Condensed) are bundled with the app, so it looks the same offline. All colours live in `src/styles/theme.css`; behaviour and class names did not change.
56. **Sharp esports pass:** square corners, a diagonal orange slash on black bands and card banners (the one repeated motif), condensed type on buttons, tabs and table heads, hard-edged button shadow. Pure CSS; no behaviour changes.
57. **Theme v3 (midnight navy, cloud white, electric lime):** navy is the foundation, cloud white is the type colour, lime is the single accent (primary buttons, active tab, focus, the slash). Status colours are separate so they stay meaningful: green dot = running, hollow ring = not live yet, grey dot with tick = finished, ring with bar = cancelled. `StatusBadge` is the one place that draws them.
58. **Effects kit:** button shine/glow/underline, animated toggle switch, custom checkbox/radio, styled dropdown (keyboard accessible), custom scrollbar, spinner/skeleton/dots loaders, card hover lift, hero scroll cue. All written for this project (inspired by the common Uiverse-style effects; Uiverse is MIT licensed, but no code was copied). All motion respects `prefers-reduced-motion`. A live catalogue is at `/ui-kit`.
59. **Slim header:** brand, three links (Tournaments, Teams, Leaderboard), a search box, a Help icon and one account menu. Dashboard, Players, Notifications and Logout moved into the account menu; the dashboard pages got a left sidebar for the same shortcuts. On phones the nav folds into a hamburger and search shrinks to an icon.
60. **Header search:** debounced, `/` focuses it, results show the status dot; "See all results" opens `/tournaments?search=`.
61. **No fake testimonials or pricing:** the home page shows real data instead (running now, biggest prize pools, hall of fame from the leaderboard). Pricing does not apply, as events are free to join.
62. **Motion:** original CSS/JS only (split-text headline, cursor spotlight, count-up numbers, tilt cards, one-time splash screen, skeleton cards). All of it stops under `prefers-reduced-motion`; the splash is skipped in automated browsers.
63. **Auth pages** use a split layout (brand panel plus form) with plain-language headings; a shared footer was added to every page.
64. **Past events archive (real data) is separate from demo data:** `apps/archive` has its own tables (`PastEvent`, `Placing`, `Award`). `seed_demo --reset` never touches them; a test proves it. Partner organizations gave rankings and awards but not match-by-match results, so the archive stores final placings and awards, not brackets.
65. **Entered through the app:** admins and organizers add events, placings and awards with pictures from forms. Anyone can read; only the creator or an admin can change or delete. Imported or typed records look the same to visitors.
66. **Pictures:** uploads are checked with Pillow (real image, JPG/PNG/WebP, at most 5 MB), shrunk to 1600 px and saved as WebP. Files live in the `media` folder (a Docker volume in production, served by Caddy at `/media`); the database keeps only the file path. `backup.sh` now archives the media volume too.
67. **Money is optional and honest:** prize amounts and dates may be left empty; the site shows "Not announced" instead of inventing a number.
68. **Bulk import is a dry run first:** `import_archive FILE... [--commit]` reads the Markdown files made from the organizations' posters, prints what it would create, and saves only with `--commit`. Re-running skips events already imported (`--replace` redoes them). Where a team has two spellings (table vs poster) it keeps the table's unless `--prefer poster` is given and always prints a warning. Only "Display images" become pictures (`--images-dir`); standings screenshots are sources, not shown on the site.
69. **Scrims are labelled, not separated:** past events have a type (Tournament or Scrim). Scrims are practice sessions with little or no prize money, so they stay in the same archive with a badge and a filter instead of a second section. The Markdown files use an optional `Type: Scrim` line; events without it count as tournaments.
70. **Battle royale games use a points table, not a bracket:** PUBG Mobile and Free Fire (format `BATTLE_ROYALE`) have one lobby where every team plays each game. Brackets are refused for them; Valorant, COD Mobile and similar games keep single/double elimination and round robin. Game and format must match when an event is created or when either is changed, so older events stay editable.
71. **Scoring per game:** placement points from an editable table (default 1st 10, 2nd 6, 3rd 5, 4th 4, 5th 3, 6th 2, 7th-8th 1, everything else 0) plus kills x points per kill (default 1). Standings add up all games, or one day. Tie-breaks follow PMGC: total, most 1st places (WWCD), placement points, kill points, better finish in the last game.
72. **Many games, many days:** a tournament can have several games per day over several days; a game can be corrected or deleted (later games are renumbered). The organizer starts the event (closes registration), enters each game, then finishes it.
73. **Scrims are an event type for organizers:** single day only, no prizes, never counted in global rankings. Finishing a scrim skips prizes and leaderboard updates.
74. **Global points for points-table events:** wins x 3 (WWCDs) plus the 20/12/6 placement bonus for the top three; games without a win are not counted as losses.
75. **No site-wide leaderboard per game for now:** points from different tournaments only mean something with a lot of real data, so the Leaderboard link is removed from the menus, footer and home page (the page still exists at `/leaderboard`). Each tournament has its own ranking: the Points table for PUBG/Free Fire, Standings for bracket games.
76. **Past results can carry a points table:** placings have optional Games, WWCD, Place pts, Kill pts and Total columns (PMGC-style posters). The `.md` format takes them as `key=value` after the team, e.g. `1 | TEAM | shot.jpg | total=120 wwcd=3 place=70 kills=50 matches=8`. The page shows the columns only when the data has them.
77. **Posters are read by a vision model, then reviewed once:** "Add from poster" takes 1-6 pictures, sends them to Gemini (free tier, `GEMINI_API_KEY`) or Claude (`ANTHROPIC_API_KEY`, used first when set), and shows an editable draft with warnings (rows that do not add up, totals out of order). Nothing is saved until the organizer presses Save; the save is all-or-nothing. Without a key the page says how to set one up. Free-tier content may be used by Google to improve its products, so pictures with personal details must not be uploaded.
78. **Two ways to run a points-table event:** live (start, enter each game, finish) or results only (the organizer types each team's Games, WWCD, Place pts, Kill pts and Total once, optionally finishing in the same step). A final table cannot be mixed with games entered one by one; ranks come from the totals with the usual tie-breaks. Scrims and tournaments both support both ways.
79. **PUBG Mobile first:** it is the only game open for now. Free Fire, Valorant, COD Mobile and the newly listed CS2 and Dota 2 show a "Coming soon" badge on the games pages, home page and side rail, and are greyed out in the organizer's game list. Their code (brackets, and the points table for Free Fire) stays in place so they can be switched on later by removing one flag in `GameArt.jsx`. CS2 and Dota 2 are 1-team-vs-1-team games and would use brackets.
80. **One real admin, no demo admin:** `manage.py create_admin` creates the single ADMIN account (password typed hidden or taken from `EGS_ADMIN_PASSWORD`, never from the command line or git) and removes the admin role from every other account (demo accounts are deleted). The site's user management refuses to create or promote another ADMIN. `seed_demo` no longer creates an admin.
81. **Scrims have no prizes, and points always decide the order:** a scrim's prize pool is forced to zero (tournaments and past events) and prize columns are hidden for scrims. Every points table is sorted by total points first (tie-breaks: WWCD, place pts, kill pts, last game); past results and poster drafts with totals are re-ranked by points so a team with more points can never sit below a team with fewer.
82. **Any organizer can correct a past event:** imported events (made from the `.md` files) and other organizers' events can be edited by every organizer and admin: event details, adding rows, and editing a row in place (team, games, WWCD, place pts, kill pts, total, prize). Only the creator or an admin can delete a whole event.
83. **Importing points into events that already exist:** `import_archive` now fills missing points (Games, WWCD, Place pts, Kill pts, Total) into events that were imported earlier, matched by place and team name, and never overwrites a value already there. The data files carry the points for 6 of the 8 events (PMPS D3, Tier 1-3, Weekend Clash, Battle for Glory); Instant Showdown and Underdog League still need theirs.

## 84. Waitlist and withdraw (branch registration-features)
A full tournament lets players or team captains join a waitlist (first come, first served). Withdrawing before the event starts frees the slot and the head of the waitlist is registered automatically and notified. The waitlist is its own table, so brackets and points tables keep reading only real registrations.

## 85. Check-in
Organizers can require check-in. Starting the event is blocked until the organizer closes check-in, which removes entries that did not check in and fills those slots from the waitlist. Promoted entries count as checked in.

## 86. Duplicate tournament
One click copies the settings (name gets "(2)", dates move one week later, nobody registered). Only the organizer or an admin can do it.

## 87. Public player profile
`/players/<id>` is public and shows only results (teams, tournaments played, wins, podiums, prize money, recent events). No email, phone or contact details. There is still no global player ranking.
