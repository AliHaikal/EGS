/* Written articles. Recaps and previews are generated from live data in pages/viewer/Blog*.jsx.
   Block types: h (heading), p (paragraph), ul (list), quote, note. */

export const GOALS = {
  slug: "why-we-built-egs",
  kind: "Story",
  game: null,
  title: "Why we built EGS: our goals and objectives",
  excerpt: "Local esports in Pakistan runs on spreadsheets, WhatsApp groups and screenshots. EGS is our final year project to give it a proper home.",
  author: "Ali Abdullah and Tasbeeha Talat",
  date: "2026-03-31",
  read: 4,
  body: [
    { t: "p", v: "Esports is one of the fastest-growing parts of digital entertainment, and Pakistan has a huge community of players in PUBG Mobile, Free Fire, Valorant and more. But the events that community runs every week are still managed by hand: registrations in a chat group, brackets drawn in a spreadsheet, results posted as screenshots. When something goes wrong there is no record to point to." },
    { t: "p", v: "EGS, the Esport Gaming System, is our Bachelor of Computer Science final year project at FUUAST Islamabad. We built it to show that a small, free, well-made platform can replace that pile of tools." },
    { t: "h", v: "The problems we set out to fix" },
    { t: "ul", v: [
      "No live view of brackets, schedules or results, which leads to confusion and disputes between teams.",
      "No player profile, so players cannot track their own wins, losses and growth.",
      "Messy team rosters: last-minute substitutions, incomplete registrations, disqualifications.",
      "Results typed in by hand with no audit trail, so mistakes and bias are hard to catch.",
      "No single place to watch matches, so audiences chase links across platforms.",
      "No history. Once an event ends, its results disappear into a social media feed." ] },
    { t: "h", v: "Our objectives" },
    { t: "ul", v: [
      "Automate the boring parts: brackets, schedules, points tables and rankings update the moment a result is entered.",
      "Fit how Pakistani communities really play. Battle royale games like PUBG Mobile are scored with placement and kill points, not brackets, so EGS has a points table built for them, plus an offline mode for organizers who run an event first and enter the final table afterwards.",
      "Keep a permanent record. The Past events archive holds real results from partner organizers, with champions, full standings and award winners.",
      "Be transparent. Every result, ranking and prize is visible to participants, and every role only sees what it needs.",
      "Make it free to start and light to run, so any community can host an event without a budget." ] },
    { t: "h", v: "What is built today" },
    { t: "p", v: "Accounts with four roles (player, organizer, admin, viewer), teams and invitations, tournaments with single elimination, double elimination, round robin and battle royale points tables, live notifications, embedded YouTube and Twitch streams, prize payout rules, scrims, and the archive of past events. It is backed by more than 340 automated tests." },
    { t: "h", v: "Where we want to take it" },
    { t: "p", v: "PUBG Mobile is our focus first, and the other games on the site are marked as coming soon until we have organizers running them. After that: a mobile app, ranking systems that reward consistency, anti-cheat reporting, and sponsor tools so organizers can fund their prize pools." },
    { t: "quote", v: "A tournament is only as good as its record. We want every result to be one click away, years later." },
    { t: "p", v: "None of this is possible without the organizers who trusted us with their real results. You can see who they are on the Credits page." },
  ],
};

const guide = (slug, game, title, excerpt, body) => ({ slug, kind: "Guide", game, title, excerpt, author: "EGS team", date: "2026-12-01", read: 3, body });

export const GUIDES = [
  guide("guide-pubg-mobile", "PUBG Mobile", "PUBG Mobile on EGS: how a points table works",
    "Placement plus kills. Here is how a lobby is scored, how ties break, and how to run your own event.",
    [
      { t: "p", v: "PUBG Mobile tournaments are not played in brackets. A lobby of squads drops into the same match, and the whole event is decided on a points table built across many games." },
      { t: "h", v: "How points are earned" },
      { t: "p", v: "Every game, each team scores points for the place it finishes in, plus points for every elimination. EGS starts every event with a common placement table (10 points for the win, then 6, 5, 4, 3, 2, 1, 1 down to eighth place, none after that) and 1 point per kill. Organizers can change both before they start." },
      { t: "h", v: "How ties are broken" },
      { t: "ul", v: ["Most total points.", "Most chicken dinners (winning a game).", "Most placement points.", "Most kill points.", "Best finish in the last game."] },
      { t: "h", v: "Two ways to run an event" },
      { t: "p", v: "Run it live: start the event, add each game as it finishes, and the standings update for everyone watching. Or enter results only: if the event already happened, type the final table (games played, chicken dinners, placement, kill and total points) and finish it in one step." },
      { t: "h", v: "Scrims" },
      { t: "p", v: "Practice matches have their own event type. They are single-day, carry no prize pool and do not count toward rankings, so teams can use them to warm up without any pressure." },
      { t: "note", v: "PUBG Mobile is the first game open on EGS. Create a team, find an event under Tournaments and register." },
    ]),
  guide("guide-free-fire", "Free Fire", "Free Fire on EGS: what to expect",
    "Free Fire uses the same points-table engine as PUBG Mobile. It opens once organizers start running events.",
    [
      { t: "p", v: "Free Fire is also a squad battle royale, so it is scored the same way as PUBG Mobile on EGS: placement points plus kill points across several games, with a points table instead of a bracket." },
      { t: "p", v: "The tables are editable per tournament, which matters because different organizers use different placement scales. Whatever scale an organizer chooses is shown on the tournament page before anyone registers." },
      { t: "note", v: "Free Fire is marked Coming soon on EGS. The engine is built and tested; we are waiting for the first organizers." },
    ]),
  guide("guide-valorant", "Valorant", "Valorant on EGS: brackets and round robin",
    "A 5v5 tactical shooter played in matches, which is exactly what EGS brackets are built for.",
    [
      { t: "p", v: "Valorant is played as best-of series between two teams, so it fits the classic tournament formats: single elimination, double elimination and round robin." },
      { t: "p", v: "On EGS the organizer picks the format and a seeding mode, registrations close, and the bracket is generated in one click. Results are entered per match, the winner advances automatically and the standings update live." },
      { t: "note", v: "Valorant is marked Coming soon. Demo events on the site show how its brackets look." },
    ]),
  guide("guide-cod-mobile", "COD Mobile", "COD Mobile on EGS: two formats, one game",
    "COD Mobile has both a battle royale mode and 5v5 modes, so we plan to support either format per event.",
    [
      { t: "p", v: "Call of Duty: Mobile is unusual: its battle royale mode is scored like PUBG Mobile, while its multiplayer modes are played as 5v5 matches. Esports are mostly 5v5, so organizers will want brackets." },
      { t: "p", v: "Our plan is to let an organizer choose either a points table or a bracket for COD Mobile events." },
      { t: "note", v: "COD Mobile is marked Coming soon." },
    ]),
  guide("guide-cs2", "CS2", "CS2 on EGS: a classic bracket game",
    "Counter-Strike 2 is a 5v5 round-based shooter, played as best-of series. Brackets and round robin apply.",
    [
      { t: "p", v: "CS2 matches are won by the first team to take enough rounds, and tournaments are run as bracket or round robin events. That is the part EGS automates: seeding, match creation, advancing winners and publishing standings." },
      { t: "note", v: "CS2 is marked Coming soon on EGS." },
    ]),
  guide("guide-dota-2", "Dota 2", "Dota 2 on EGS: best-of series made easy",
    "Dota 2 is a 5v5 MOBA. Series results and brackets are handled the same way as any other match game.",
    [
      { t: "p", v: "Dota 2 events are usually double elimination or group stages followed by playoffs. EGS supports single and double elimination and round robin, and shows each team's path through the bracket." },
      { t: "note", v: "Dota 2 is marked Coming soon on EGS." },
    ]),
];

export const HOW_TO = {
  slug: "guide-run-an-event",
  kind: "Guide",
  game: null,
  title: "How to run an event on EGS in ten minutes",
  excerpt: "From creating the tournament to finishing it and awarding prizes, step by step for organizers.",
  author: "EGS team",
  date: "2026-12-10",
  read: 3,
  body: [
    { t: "h", v: "1. Create the event" },
    { t: "p", v: "Sign in as an organizer, open New tournament and pick the game. Battle royale games get a points table, other games get a bracket format. Set the dates and the maximum number of teams." },
    { t: "h", v: "2. Let teams register" },
    { t: "p", v: "Captains register their teams from the tournament page." },
    { t: "h", v: "3. Start the event" },
    { t: "p", v: "When registration closes, start the event. Brackets are generated for match games; points-table games open for results." },
    { t: "h", v: "4. Enter results" },
    { t: "p", v: "Enter each match or game as it finishes. Rankings, brackets and notifications update live. If you run the event offline, you can instead type the final table afterwards." },
    { t: "h", v: "5. Finish and pay out" },
    { t: "p", v: "Finishing locks the results, awards the prizes according to the payout rules you set and records the event permanently." },
  ],
};

export const STATIC_POSTS = [GOALS, HOW_TO, ...GUIDES];
export const bySlug = (slug) => STATIC_POSTS.find((p) => p.slug === slug) || null;
