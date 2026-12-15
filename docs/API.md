# EGS API Specification Plan (`API.md`)

Base URL: `/api/` (REST JSON) and `/ws/` (WebSockets via Django Channels).

## 0. Health
- `GET /api/health/` — Public liveness probe (used by Docker health checks; exempt from the HTTPS redirect)

## 1. Auth & User Management (`accounts`)
- `POST /api/auth/register/` — Public registration (`PLAYER`, `ORGANIZER`, `VIEWER`)
- `POST /api/auth/login/` — Login with `username` or `email` + password -> JWT `access`, `refresh`, `user`, `redirect_to` (`SRS-20..24`)
- `POST /api/auth/token/refresh/` — Refresh access JWT
- `POST /api/auth/logout/` — Blacklist refresh token (`SRS-33..35`)
- `POST /api/auth/change-password/` — Authenticated password change (`SRS-25..28`)
- `POST /api/auth/forgot-password/` — Request email OTP/reset link (`SRS-29..30`)
- `POST /api/auth/reset-password/` — Verify OTP/token and set new password (`SRS-31..32`)
- `GET /api/auth/me/` — Current authenticated user info + onboarding state
- `GET/POST /api/users/` — Admin paginated list with `?role=&status=&search=` and Admin user creation (`SRS-01..05, SRS-16..19`)
- `GET/PATCH /api/users/{id}/` — Admin/Authorized view & update user (`SRS-06..11`)
- `POST /api/users/{id}/block/` — Admin block/unblock user (`SRS-12..15`)

## 2. Players (`players`)
- `GET/POST /api/players/` — Admin/Organizer list with `?game=&team=&status=&rank=&search=`, or register player profile (`SRS-52..55, SRS-60..61`)
- `GET/PATCH /api/players/me/` — Own profile view & update (`SRS-57..59`)
- `GET /api/players/{id}/` — View player profile, match history, global rank, awarded prizes (`SRS-56, SRS-93, SRS-112`)

## 3. Teams (`teams`)
- `GET/POST /api/teams/` — Public list (`?game=&status=&search=`) & Player create team (`SRS-62..65, SRS-70..71`)
- `GET /api/teams/{id}/` — Public team detail (`SRS-70..71`)
- `POST /api/teams/{id}/invite/` — Captain invites player by username (`SRS-66, SRS-69`)
- `GET /api/teams/invitations/mine/` — Current player's pending invitations
- `POST /api/teams/invitations/{id}/respond/` — Accept/decline invitation (`SRS-67, SRS-69`)
- `DELETE /api/teams/{id}/members/{player_id}/` — Captain removes member (`SRS-68`)
- `POST /api/teams/{id}/disband/` — Captain or Admin disbands team (`SRS-72..73`)

## 4. Tournaments (`tournaments`)
- `GET/POST /api/tournaments/` — Public paginated list (`?game=&status=&format=&date_from=&date_to=&search=`) & Organizer create (`SRS-36..40, SRS-49..51`)
- `GET/PATCH /api/tournaments/{id}/` — Public detail & Organizer pre-start update (`SRS-41..45`)
- `POST /api/tournaments/{id}/cancel/` — Organizer/Admin cancel + notify (`SRS-46..48`)
- `POST /api/tournaments/{id}/register/` — Player/Team enroll in tournament with max-participant check
- `GET /api/tournaments/{id}/registrations/` — Public list of registered teams or players
- Tournament list filter `?organizer=<user id>` returns one organizer's tournaments

## 5. Brackets & Matches (`matches`)
- `POST /api/tournaments/{id}/generate-bracket/` (body `{"force": true}` closes registration early) — Organizer generates Single/Double Elim or Round Robin bracket (`SRS-74..77`)
- `GET /api/tournaments/{id}/bracket/` — Public bracket tree/grid JSON (`SRS-77`)
- `GET /api/matches/` — List matches (`?tournament=&status=&team=&player=`)
- `GET /api/matches/{id}/` — Public match detail (`SRS-85..86`)
- `PATCH /api/matches/{id}/schedule/` — Organizer schedules match with conflict detection (`SRS-78..80`)
- `POST /api/matches/{id}/start/` — Organizer sets an upcoming match to LIVE (`SRS-86`)
- `POST /api/matches/{id}/submit-result/` — Organizer submits winner, advances bracket, updates leaderboard & prizes (`SRS-81..84`)

## 6. Leaderboard & Ranking (`leaderboard`)
- `GET /api/leaderboard/` — Public tournament/global leaderboards (`?type=player|team&game=&tournament=&period=7d|30d|all`) (`SRS-87..93`)

## 7. Streaming (`streaming`)
- `GET/POST /api/streams/` — Public stream list & Organizer link URL (`SRS-94..96, SRS-101..103`)
- `PATCH/DELETE /api/streams/{id}/` — Organizer replace/remove stream (`SRS-104`)
- `POST /api/streams/{id}/toggle-mock-live/` — Manual LIVE switch while no API keys are set
- `POST /api/streams/{id}/refresh/` — Check live status now via YouTube/Twitch API (needs keys)

## 8. Prize Pool (`prizes`)
- `GET /api/tournaments/{id}/prizes/` — Public prize breakdown & awards (`SRS-109, SRS-111`)
- `PUT /api/tournaments/{id}/prize-rules/` — Organizer sets distribution rules summing to 100% (`SRS-105..107`)

## 9. Notifications & Admin (`notifications`)
- `GET /api/notifications/` — User's notifications + unread count (`SRS-113..114`)
- `POST /api/notifications/{id}/read/` — Mark notification read (`SRS-115`)
- `POST /api/notifications/read-all/` — Mark all read
- `GET/POST /api/dispute-reports/` — Submit DisputeReport (`DISPUTE|ISSUE|FLAGGED_ACCOUNT`); users see their own, Admin sees all (`SRS-119`)
- `PATCH /api/dispute-reports/{id}/` — Admin resolve/dismiss DisputeReport (`sets reviewed_by`)
- `GET /api/admin/stats/` — Admin dashboard overview stats (Phase 6)

## 10. WebSocket Channels
- `ws/notifications/?token=<access JWT>` — Authenticated per-user notification stream (`SRS-113..120`)
- `ws/tournaments/<tournament_id>/` — Public; sends `{type: "updated", scope: [bracket|standings|prizes|streams|tournament]}` so the page refetches (`SRS-88, SRS-100`)
