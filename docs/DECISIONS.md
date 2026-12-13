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
