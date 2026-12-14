# EGS User Manual

Esport Gaming System (EGS) - how to use the platform as a **Viewer**, **Player**, **Organizer** or **Admin**.
The same short guides are inside the app under **Help**, and a welcome tour starts the first time you sign in (replay it from Help).

## 1. Getting started (everyone)

| I want to... | Do this |
|---|---|
| Create an account | **Register** (top right). Pick a role: Player, Organizer or Viewer. Passwords need at least 8 characters with both letters and numbers, and must not be a common or easily guessed password. |
| Sign in | **Login** with your username or email. Too many wrong attempts are temporarily blocked. |
| Reset a forgotten password | **Login -> Forgot password**. A 6-digit code is emailed to you; it expires quickly and is burned after 5 wrong tries. |
| Change my password | Dashboard -> **Change password**. |
| Get help | **Help** in the top bar: role guides, FAQ and the tour. Hover or tap the **?** icons next to fields. |
| See alerts | The **bell** shows unread alerts live. **View all** opens the inbox. |
| Report a problem | Bell -> View all -> **Report a problem** (issue, dispute, or flag an account). |

Blocked accounts cannot sign in.

## 2. Viewers (no account needed to watch)

* **Tournaments**: browse and filter by game, status and search. Open one for details.
* Tournament tabs: **Bracket** (winners, losers, grand final or round robin), **Standings**, **Prizes**, **Streams**.
* The page updates **live** - no refresh needed. A green "updating live" tag shows the connection is active.
* **Streams**: YouTube and Twitch players are embedded; Streamlabs opens in a new tab. A red/green **LIVE** badge shows who is on air.
* **Leaderboard**: players or teams, filter by game and period (all time, 30 days, 7 days).

## 3. Players

1. **Profile**: Dashboard -> set your in-game name, games and contact details. Your email and contact details are visible only to you, Organizers and Admins.
2. **Join a tournament**: Tournaments -> choose an *Upcoming* one -> **Register**. Registration closes at the deadline, when it is full, or when the bracket is generated.
3. **Teams**: Teams -> **Create team** (you become captain). Captains invite players (they accept from their Dashboard), remove members, transfer captaincy or disband. A roster holds up to 10 players. Team tournaments are registered by the captain and respect the tournament's team size limit.
4. **During a tournament**: you get alerts when the bracket is ready, when your match is scheduled, when results are in, and when a stream goes live.
5. **After**: your Dashboard shows match history (W/L), global rank, points and prizes won.

Scoring: a win is 3 points. The top three finishers also earn bonus points on the global ranking (20 / 12 / 6).

## 4. Organizers

All Player and Viewer features plus:

1. **Create a tournament**: Dashboard -> **New tournament**. Set game, format (Single Elimination, Double Elimination, Round Robin), who enters (teams or solo players), maximum entries, dates, registration deadline, seeding (random or ranked) and prize pool. You can edit or cancel your own tournaments; cancelling asks for confirmation and notifies everyone entered.
2. **Generate the bracket**: tournament -> **Bracket** -> **Generate bracket**. If registration is still open you are asked to close it first. Needs at least 2 entries (3 for Double Elimination). Byes are added automatically.
3. **Run matches**: click a match -> **Schedule** (clashes for the same team/player are rejected) -> **Start match** -> pick the **winner**, optionally enter scores -> **Submit result**. Winners advance automatically; the tournament completes when the last match is done. **Results cannot be changed.**
4. **Prizes**: Prizes tab -> set a percentage per place. Total must be exactly **100%**. Prizes are assigned automatically at the end.
5. **Streams**: Streams tab -> paste a YouTube, Twitch or Streamlabs link (https), optionally attach it to one match. Use **Set LIVE** / **Check now** (without API keys LIVE is switched by hand).
6. **Players**: top bar -> **Players** lists all players (search, filter by game/status) and lets you **register a player** account.

## 5. Admins

All Organizer features (on any tournament) plus the **Admin dashboard**:

* **Overview**: totals for users, players, teams, tournaments, live matches/streams and open reports; sign-ups for the last 14 days; users by role; tournaments by game.
* **Users**: create, search, filter, edit, and **block/unblock** accounts (blocking asks for confirmation; you cannot change your own role).
* **Players**: same list and register form as Organizers.
* **Reports**: bell -> View all -> **Review reports**. Resolve or dismiss with an optional note; the reporter is notified. Reviewed reports cannot be changed.
* You are alerted when new users, tournaments or reports arrive.

## 6. Troubleshooting

| Problem | Reason / fix |
|---|---|
| "Registration is closed" | Past the deadline, tournament full, or bracket already generated. |
| Can't generate a bracket | Needs enough entries and an Upcoming tournament; not allowed twice. |
| Can't submit a result | Only the owner (or an Admin) can, the tournament must be Ongoing, both scores must be given together and cannot tie. |
| Stream never shows LIVE | Platform keys are not configured: the organizer switches LIVE by hand. |
| Notifications not live | The socket reconnects automatically; the inbox is always up to date. |
| Too many requests | Login, registration and password reset are rate-limited. Wait a minute and retry. |
