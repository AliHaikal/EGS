# EGS Requirements Traceability Matrix (`TRACEABILITY.md`)

Maps every requirement `SRS-01..SRS-120` (and Use Cases `UC-01..UC-26`) to its backend app/files, API endpoints, frontend views, and tests.

> Updated at the end of each RUP phase.

| SRS-ID | Use Case | Module | Target App | Implementation File / Endpoint / Test | Status |
|---|---|---|---|---|---|
| SRS-01 | UC-01 | User Management | `accounts` | `apps/accounts/views.py` (`UserViewSet.create`), `AdminDashboardPage.jsx`, `test_admin_create_user_and_bcrypt_hash` | Done |
| SRS-02 | UC-01 | User Management | `accounts` | `apps/accounts/serializers.py` (`AdminCreateUserSerializer`), `AdminDashboardPage.jsx`, `test_admin_create_user_rejects_duplicate_username_and_email` | Done |
| SRS-03 | UC-01 | User Management | `accounts` | `apps/accounts/models.py` (`User.username`, `User.email`), `AdminCreateUserSerializer` | Done |
| SRS-04 | UC-01 | User Management | `accounts` | `apps/accounts/views.py` (`UserViewSet.create`) | Done |
| SRS-05 | UC-01 | User Management | `accounts` | `UserViewSet.create`, `AdminDashboardPage.jsx` success banner | Done |
| SRS-06 | UC-02 | User Management | `accounts` | `UserViewSet` (`search_fields`), `AdminDashboardPage.jsx`, `test_admin_list_search_filter_and_pagination` | Done |
| SRS-07 | UC-02 | User Management | `accounts` | `UserSerializer` (`GET /api/users/{id}/`), `AdminDashboardPage.jsx` | Done |
| SRS-08 | UC-03 | User Management | `accounts` | `UserViewSet.retrieve` + `UserViewSet.update`, `AdminDashboardPage.jsx` Edit modal | Done |
| SRS-09 | UC-03 | User Management | `accounts` | `AdminUpdateUserSerializer` (`PATCH /api/users/{id}/`), `AdminDashboardPage.jsx` | Done |
| SRS-10 | UC-03 | User Management | `accounts` | `AdminUpdateUserSerializer.validate` no-change check, `test_admin_update_user_rejects_no_change` | Done |
| SRS-11 | UC-03 | User Management | `accounts` | `UserViewSet.update` confirmation, `AdminDashboardPage.jsx` banner | Done |
| SRS-12 | UC-04 | User Management | `accounts` | `UserViewSet.block`, `services.block_or_unblock_user`, `AdminDashboardPage.jsx` | Done |
| SRS-13 | UC-04 | User Management | `accounts` | `AdminDashboardPage.jsx` Block/Unblock confirmation modal | Done |
| SRS-14 | UC-04 | User Management | `accounts` | `User.status = 'BLOCKED'`, `test_admin_block_user_rejects_existing_jwt_and_future_logins` | Done |
| SRS-15 | UC-04 | User Management | `accounts` | `ActiveUserJWTAuthentication.get_user`, `client.js`, `test_admin_block_user_rejects_existing_jwt_and_future_logins` | Done |
| SRS-16 | UC-05 | User Management | `accounts` | `StandardResultsPagination` (`GET /api/users/`), `AdminDashboardPage.jsx` pagination, `test_admin_list_search_filter_and_pagination` | Done |
| SRS-17 | UC-05 | User Management | `accounts` | `UserSerializer`, `AdminDashboardPage.jsx` table columns | Done |
| SRS-18 | UC-05 | User Management | `accounts` | `DjangoFilterBackend` (`role`, `status`) + `SearchFilter`, `AdminDashboardPage.jsx` filters | Done |
| SRS-19 | UC-05 | User Management | `accounts` | `UserViewSet.queryset` evaluated per request + `loadUsers` | Done |
| SRS-20 | UC-06 | Security Management | `accounts` | `LoginView`, `services.authenticate_user`, `LoginPage.jsx`, `test_login_by_username_or_email_and_role_redirect` | Done |
| SRS-21 | UC-06 | Security Management | `accounts` | `authenticate_user` (`AuthenticationFailed` 401), `LoginPage.jsx` error alert | Done |
| SRS-22 | UC-06 | Security Management | `accounts` | `authenticate_user` (`PermissionDenied` 403), `ActiveUserJWTAuthentication` | Done |
| SRS-23 | UC-06 | Security Management | `accounts` | `services.get_dashboard_redirect`, `LoginPage.jsx` + `ProtectedRoute.jsx` | Done |
| SRS-24 | UC-06 | Security Management | `accounts` | `simplejwt` `RefreshToken.for_user`, `AuthContext.jsx`, `client.js` | Done |
| SRS-25 | UC-07 | Security Management | `accounts` | `ChangePasswordView`, `services.change_user_password`, `ChangePasswordCard.jsx`, `test_change_password_rules` | Done |
| SRS-26 | UC-07 | Security Management | `accounts` | `services.validate_password_complexity`, `ChangePasswordCard.jsx` | Done |
| SRS-27 | UC-07 | Security Management | `accounts` | `change_user_password` same-password check | Done |
| SRS-28 | UC-07 | Security Management | `accounts` | `ChangePasswordView` confirmation, `ChangePasswordCard.jsx` | Done |
| SRS-29 | UC-08 | Security Management | `accounts` | `ForgotPasswordView`, `ForgotPasswordPage.jsx`, `test_forgot_and_reset_password_otp_flow` | Done |
| SRS-30 | UC-08 | Security Management | `accounts` | `PasswordResetOTP` + `send_mail` console backend | Done |
| SRS-31 | UC-08 | Security Management | `accounts` | `ResetPasswordView`, `services.reset_password_with_otp`, `ForgotPasswordPage.jsx` step 2 | Done |
| SRS-32 | UC-08 | Security Management | `accounts` | `ResetPasswordView` confirmation, `ForgotPasswordPage.jsx` | Done |
| SRS-33 | UC-09 | Security Management | `accounts` | `LogoutView`, `Navbar.jsx` Logout button | Done |
| SRS-34 | UC-09 | Security Management | `accounts` | `services.blacklist_refresh_token`, `test_logout_blacklists_refresh_token` | Done |
| SRS-35 | UC-09 | Security Management | `accounts` | `AuthContext.logout` + `Navbar.jsx` navigate `/login` | Done |
| SRS-36 | UC-10 | Tournament Management | `tournaments` | `POST /api/tournaments/` — `apps/tournaments/{serializers,services,views}.py`, `TournamentsPage/TournamentDetailPage/TournamentFormPage.jsx`, `test_tournaments.py` | Done |
| SRS-37 | UC-10 | Tournament Management | `tournaments` | Tournament field validation — `apps/tournaments/{serializers,services,views}.py`, `TournamentsPage/TournamentDetailPage/TournamentFormPage.jsx`, `test_tournaments.py` | Done |
| SRS-38 | UC-10 | Tournament Management | `tournaments` | Unique `Tournament.name` — `apps/tournaments/{serializers,services,views}.py`, `TournamentsPage/TournamentDetailPage/TournamentFormPage.jsx`, `test_tournaments.py` | Done |
| SRS-39 | UC-10 | Tournament Management | `tournaments` | Public visibility after creation — `apps/tournaments/{serializers,services,views}.py`, `TournamentsPage/TournamentDetailPage/TournamentFormPage.jsx`, `test_tournaments.py` | Done |
| SRS-40 | UC-10 | Tournament Management | `tournaments` | Creation confirmation — `apps/tournaments/{serializers,services,views}.py`, `TournamentsPage/TournamentDetailPage/TournamentFormPage.jsx`, `test_tournaments.py` | Done |
| SRS-41 | — | Tournament Management | `tournaments` | `GET /api/tournaments/{id}/` — `apps/tournaments/{serializers,services,views}.py`, `TournamentsPage/TournamentDetailPage/TournamentFormPage.jsx`, `test_tournaments.py` | Done |
| SRS-42 | — | Tournament Management | `tournaments` | Status `UPCOMING/ONGOING/COMPLETED/CANCELLED` — `apps/tournaments/{serializers,services,views}.py`, `TournamentsPage/TournamentDetailPage/TournamentFormPage.jsx`, `test_tournaments.py` | Done |
| SRS-43 | — | Tournament Management | `tournaments` | `PATCH /api/tournaments/{id}/` before start — `apps/tournaments/{serializers,services,views}.py`, `TournamentsPage/TournamentDetailPage/TournamentFormPage.jsx`, `test_tournaments.py` | Done |
| SRS-44 | — | Tournament Management | `tournaments` | Reject no-change tournament updates — `apps/tournaments/{serializers,services,views}.py`, `TournamentsPage/TournamentDetailPage/TournamentFormPage.jsx`, `test_tournaments.py` | Done |
| SRS-45 | — | Tournament Management | `tournaments` | Update save + confirmation — `apps/tournaments/{serializers,services,views}.py`, `TournamentsPage/TournamentDetailPage/TournamentFormPage.jsx`, `test_tournaments.py` | Done |
| SRS-46 | UC-11 | Tournament Management | `tournaments` | `POST /api/tournaments/{id}/cancel/` — `apps/tournaments/{serializers,services,views}.py`, `TournamentsPage/TournamentDetailPage/TournamentFormPage.jsx`, `test_tournaments.py` | Done |
| SRS-47 | UC-11 | Tournament Management | `tournaments` | Frontend cancel confirmation modal — `apps/tournaments/{serializers,services,views}.py`, `TournamentsPage/TournamentDetailPage/TournamentFormPage.jsx`, `test_tournaments.py` | Done |
| SRS-48 | UC-11 | Tournament Management | `tournaments` | Notify registered participants — Participants are collected and `notify_many` is called; the notification hook only logs until Phase 5 (DB + WebSocket delivery). `apps/tournaments/{serializers,services,views}.py`, `TournamentsPage/TournamentDetailPage/TournamentFormPage.jsx`, `test_tournaments.py` | Partial |
| SRS-49 | — | Tournament Management | `tournaments` | `GET /api/tournaments/` — `apps/tournaments/{serializers,services,views}.py`, `TournamentsPage/TournamentDetailPage/TournamentFormPage.jsx`, `test_tournaments.py` | Done |
| SRS-50 | — | Tournament Management | `tournaments` | Filters `game, status, date_from, date_to, format` — `apps/tournaments/{serializers,services,views}.py`, `TournamentsPage/TournamentDetailPage/TournamentFormPage.jsx`, `test_tournaments.py` | Done |
| SRS-51 | — | Tournament Management | `tournaments` | Live DB query reflection — `apps/tournaments/{serializers,services,views}.py`, `TournamentsPage/TournamentDetailPage/TournamentFormPage.jsx`, `test_tournaments.py` | Done |
| SRS-52 | UC-12 | Player Profile | `players` | `POST /api/players/` / register as Player — `apps/players/*`, `PlayerDashboardPage.jsx`, `test_players.py` | Done |
| SRS-53 | UC-12 | Player Profile | `players` | Auto unique `player_code` — `apps/players/*`, `PlayerDashboardPage.jsx`, `test_players.py` | Done |
| SRS-54 | UC-12 | Player Profile | `players` | Validation + unique username check — `apps/players/*`, `PlayerDashboardPage.jsx`, `test_players.py` | Done |
| SRS-55 | UC-12 | Player Profile | `players` | Accessible to Admins & Organizers — Admin/Organizer register players via `POST /api/players/` (API + tests); no dedicated UI form yet. `apps/players/*`, `PlayerDashboardPage.jsx`, `test_players.py` | Partial |
| SRS-56 | — | Player Profile | `players` | `GET /api/players/{id}/` profile + stats — Profile and win/loss stats done; match history arrives with Phase 4 matches. `apps/players/*`, `PlayerDashboardPage.jsx`, `test_players.py` | Partial |
| SRS-57 | — | Player Profile | `players` | `GET /api/players/me/` — `apps/players/*`, `PlayerDashboardPage.jsx`, `test_players.py` | Done |
| SRS-58 | — | Player Profile | `players` | `PATCH /api/players/me/` — `apps/players/*`, `PlayerDashboardPage.jsx`, `test_players.py` | Done |
| SRS-59 | — | Player Profile | `players` | Validation + confirmation — `apps/players/*`, `PlayerDashboardPage.jsx`, `test_players.py` | Done |
| SRS-60 | — | Player Profile | `players` | `GET /api/players/` (Admin/Organizer) — `GET /api/players/` for Admin/Organizer (API + tests); no dedicated UI table yet. `apps/players/*`, `PlayerDashboardPage.jsx`, `test_players.py` | Partial |
| SRS-61 | — | Player Profile | `players` | Filters `game, team, status, rank` — Filters `game, team, status, rank` + search (API + tests); no dedicated UI yet. `apps/players/*`, `PlayerDashboardPage.jsx`, `test_players.py` | Partial |
| SRS-62 | UC-13 | Team Management | `teams` | `POST /api/teams/` — `apps/teams/{services,views}.py`, `TeamsPage/TeamDetailPage.jsx`, `test_teams.py` | Done |
| SRS-63 | UC-13 | Team Management | `teams` | Unique team name per game — `apps/teams/{services,views}.py`, `TeamsPage/TeamDetailPage.jsx`, `test_teams.py` | Done |
| SRS-64 | UC-13 | Team Management | `teams` | Creator assigned `CAPTAIN` — `apps/teams/{services,views}.py`, `TeamsPage/TeamDetailPage.jsx`, `test_teams.py` | Done |
| SRS-65 | UC-13 | Team Management | `teams` | Team creation confirmation — `apps/teams/{services,views}.py`, `TeamsPage/TeamDetailPage.jsx`, `test_teams.py` | Done |
| SRS-66 | UC-14 | Team Management | `teams` | `POST /api/teams/{id}/invite/` — `apps/teams/{services,views}.py`, `TeamsPage/TeamDetailPage.jsx`, `test_teams.py` | Done |
| SRS-67 | UC-14 | Team Management | `teams` | `POST /api/teams/invitations/{id}/respond/` — `apps/teams/{services,views}.py`, `TeamsPage/TeamDetailPage.jsx`, `test_teams.py` | Done |
| SRS-68 | UC-14 | Team Management | `teams` | `DELETE /api/teams/{id}/members/{player_id}/` — `apps/teams/{services,views}.py`, `TeamsPage/TeamDetailPage.jsx`, `test_teams.py` | Done |
| SRS-69 | UC-14 | Team Management | `teams` | Enforce max team size — `apps/teams/{services,views}.py`, `TeamsPage/TeamDetailPage.jsx`, `test_teams.py` | Done |
| SRS-70 | — | Team Management | `teams` | `GET /api/teams/{id}/` — `apps/teams/{services,views}.py`, `TeamsPage/TeamDetailPage.jsx`, `test_teams.py` | Done |
| SRS-71 | — | Team Management | `teams` | Team status `ACTIVE/DISBANDED` — `apps/teams/{services,views}.py`, `TeamsPage/TeamDetailPage.jsx`, `test_teams.py` | Done |
| SRS-72 | — | Team Management | `teams` | `POST /api/teams/{id}/disband/` — `apps/teams/{services,views}.py`, `TeamsPage/TeamDetailPage.jsx`, `test_teams.py` | Done |
| SRS-73 | — | Team Management | `teams` | Notify members on disbandment — Members are collected and `notify_many` is called; the hook only logs until Phase 5. `apps/teams/{services,views}.py`, `TeamsPage/TeamDetailPage.jsx`, `test_teams.py` | Partial |
| SRS-74 | UC-15 | Bracket & Matches | `matches` | Planned (Phase 4): `POST /api/tournaments/{id}/generate-bracket/` | Planned |
| SRS-75 | UC-15 | Bracket & Matches | `matches` | Planned (Phase 4): Single Elim, Double Elim, Round Robin | Planned |
| SRS-76 | UC-15 | Bracket & Matches | `matches` | Planned (Phase 4): Random & Ranked seeding + Byes | Planned |
| SRS-77 | UC-15 | Bracket & Matches | `matches` | Planned (Phase 4): Visual bracket tree/grid component | Planned |
| SRS-78 | — | Bracket & Matches | `matches` | Planned (Phase 4): `PATCH /api/matches/{id}/schedule/` | Planned |
| SRS-79 | — | Bracket & Matches | `matches` | Planned (Phase 4/5): Notify matched participants | Planned |
| SRS-80 | — | Bracket & Matches | `matches` | Planned (Phase 4): Concurrent schedule conflict check | Planned |
| SRS-81 | UC-16 | Bracket & Matches | `matches` | Planned (Phase 4): `POST /api/matches/{id}/submit-result/` | Planned |
| SRS-82 | UC-16 | Bracket & Matches | `matches` | Planned (Phase 4): Auto-advance winner (and loser in Double Elim) | Planned |
| SRS-83 | UC-16 | Bracket & Matches | `matches` | Planned (Phase 4): Update bracket & match history | Planned |
| SRS-84 | UC-16 | Bracket & Matches | `matches` | Planned (Phase 4): Record `result_submitted_at` + `submitted_by` | Planned |
| SRS-85 | — | Bracket & Matches | `matches` | Planned (Phase 4): `GET /api/matches/{id}/` | Planned |
| SRS-86 | — | Bracket & Matches | `matches` | Planned (Phase 4): Status `UPCOMING/LIVE/COMPLETED/CANCELLED` | Planned |
| SRS-87 | UC-17 | Leaderboard | `leaderboard` | Planned (Phase 4): Auto-recalculate on result submit | Planned |
| SRS-88 | UC-17 | Leaderboard | `leaderboard` | Planned (Phase 4/5): Real-time standings display | Planned |
| SRS-89 | UC-17 | Leaderboard | `leaderboard` | Planned (Phase 4): Player & team leaderboards | Planned |
| SRS-90 | UC-18 | Leaderboard | `leaderboard` | Planned (Phase 4): `GET /api/leaderboard/` | Planned |
| SRS-91 | UC-18 | Leaderboard | `leaderboard` | Planned (Phase 4): Filters `game, tournament, period` | Planned |
| SRS-92 | — | Leaderboard | `leaderboard` | Planned (Phase 4): Global player ranking updated per tournament | Planned |
| SRS-93 | — | Leaderboard | `leaderboard` | Planned (Phase 4): Global rank shown on player profile | Planned |
| SRS-94 | UC-19 | Streaming | `streaming` | Planned (Phase 5): `POST /api/streams/` link YouTube/Twitch/Streamlabs | Planned |
| SRS-95 | UC-19 | Streaming | `streaming` | Planned (Phase 5): Supported platform URL validator | Planned |
| SRS-96 | UC-19 | Streaming | `streaming` | Planned (Phase 5): Embedded stream player on match/tournament page | Planned |
| SRS-97 | UC-20 | Streaming | `streaming` | Planned (Phase 5): YouTube Data API v3 live check (+ mock fallback) | Planned |
| SRS-98 | UC-20 | Streaming | `streaming` | Planned (Phase 5): Twitch Helix API live check (+ mock fallback) | Planned |
| SRS-99 | UC-20 | Streaming | `streaming` | Planned (Phase 5): `LIVE` badge when active | Planned |
| SRS-100 | UC-20 | Streaming | `streaming` | Planned (Phase 5): WebSocket live status push (no refresh) | Planned |
| SRS-101 | UC-21 | Streaming | `streaming` | Planned (Phase 5): Public unauthenticated stream viewing | Planned |
| SRS-102 | UC-21 | Streaming | `streaming` | Planned (Phase 5): Display platform, streamer, viewer count | Planned |
| SRS-103 | — | Streaming | `streaming` | Planned (Phase 5): Persist `StreamLink` per match/tournament | Planned |
| SRS-104 | — | Streaming | `streaming` | Planned (Phase 5): `PATCH/DELETE /api/streams/{id}/` | Planned |
| SRS-105 | UC-22 | Prize Pool | `prizes` | Planned (Phase 4): Set total prize pool on tournament | Planned |
| SRS-106 | UC-22 | Prize Pool | `prizes` | Planned (Phase 4): `PUT /api/tournaments/{id}/prize-rules/` | Planned |
| SRS-107 | UC-22 | Prize Pool | `prizes` | Planned (Phase 4): Validate percentages sum == 100% | Planned |
| SRS-108 | UC-23 | Prize Pool | `prizes` | Planned (Phase 4): Auto-calculate amounts per placement | Planned |
| SRS-109 | UC-23 | Prize Pool | `prizes` | Planned (Phase 4): Public prize breakdown on tournament page | Planned |
| SRS-110 | UC-23 | Prize Pool | `prizes` | Planned (Phase 4): Update prize awards upon completion | Planned |
| SRS-111 | — | Prize Pool | `prizes` | Planned (Phase 4): `GET /api/tournaments/{id}/prizes/` | Planned |
| SRS-112 | — | Prize Pool | `prizes` | Planned (Phase 4): Awarded prizes shown on winner profile | Planned |
| SRS-113 | UC-24 | Notifications | `notifications` | Planned (Phase 5): Trigger notifications on key events | Planned |
| SRS-114 | UC-24 | Notifications | `notifications` | Planned (Phase 5): `GET /api/notifications/` dashboard center | Planned |
| SRS-115 | UC-24 | Notifications | `notifications` | Planned (Phase 5): `POST /api/notifications/{id}/read/` | Planned |
| SRS-116 | UC-25 | Notifications | `notifications` | Planned (Phase 5): Bracket match & schedule alerts | Planned |
| SRS-117 | UC-25 | Notifications | `notifications` | Planned (Phase 5): Tournament cancelled/rescheduled alerts | Planned |
| SRS-118 | UC-25 | Notifications | `notifications` | Planned (Phase 5): Stream live alerts | Planned |
| SRS-119 | UC-26 | Notifications | `notifications` | Planned (Phase 5/6): `DisputeReport` model & Admin dispute/issue/flag alerts | Planned |
| SRS-120 | UC-26 | Notifications | `notifications` | Planned (Phase 5/6): Admin alerts on new user/tournament | Planned |
