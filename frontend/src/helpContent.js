// Single source for the onboarding tour, the Help page and (mirrored) docs/USER_MANUAL.md (SRS 3.6).
export const TOUR = {
  PLAYER: [
    ["Welcome to EGS", "You are signed in as a Player. This 1-minute tour shows how to get into your first tournament."],
    ["1. Set up your profile", "Open Dashboard and add your in-game name and the games you play."],
    ["2. Find a tournament", "Open Tournaments, pick one that is Upcoming, and press Register. Team events need a team first (Teams → Create team)."],
    ["3. Follow the action", "The bell shows alerts (bracket ready, match time, results). The tournament page has the Bracket, Standings, Prizes and Streams tabs and updates live."],
  ],
  ORGANIZER: [
    ["Welcome to EGS", "You are signed in as an Organizer. Here is how a tournament runs from start to finish."],
    ["1. Create it", "Dashboard → New tournament. Choose the game, format, entries, dates and prize pool."],
    ["2. Generate the bracket", "When entries are in, open the tournament → Bracket → Generate bracket. This closes registration."],
    ["3. Run the matches", "Click a match to schedule it, start it and submit the winner. Results are final and advance the bracket automatically."],
    ["4. Streams and prizes", "Link a YouTube, Twitch or Streamlabs stream in the Streams tab. Set the prize split (must total 100%) in the Prizes tab."],
  ],
  ADMIN: [
    ["Welcome to EGS", "You are signed in as an Admin."],
    ["Overview", "Dashboard → Overview shows users, tournaments, live matches and open reports at a glance."],
    ["Users and players", "Use the Users tab to add, edit or block accounts, and the Players tab to register and search players."],
    ["Reports", "Open the bell → View all → Review reports to resolve or dismiss disputes and flagged accounts."],
  ],
  VIEWER: [
    ["Welcome to EGS", "You are signed in as a Viewer."],
    ["Watch and follow", "Browse Tournaments, open the Bracket and Standings, and watch live streams from the Streams tab. The Leaderboard ranks players and teams."],
  ],
};

export const FAQ = [
  ["How do I join a tournament?", "Register an account, open Tournaments, choose an Upcoming one and press Register. Team tournaments need a team captain to register the team."],
  ["Why can't I register?", "Registration closes at the deadline, when the tournament is full, or once the bracket is generated. Team events also check the roster size limit."],
  ["How do points work?", "A win is worth 3 points. The top three finishers of a tournament also get bonus points on the global leaderboard."],
  ["Can a result be changed?", "No. Results are final once submitted. If something is wrong, report it from Notifications → Report a problem and an Admin will review it."],
  ["Why is the stream not showing LIVE?", "LIVE is checked automatically when the platform keys are set up, otherwise the organizer switches it by hand."],
  ["How are prizes shared out?", "The organizer sets a percentage per place (total 100%). Prizes are assigned automatically when the tournament finishes and appear on the winner's dashboard."],
  ["I forgot my password.", "Use Forgot password on the login page. You get a 6-digit code by email that expires after a short time."],
];
