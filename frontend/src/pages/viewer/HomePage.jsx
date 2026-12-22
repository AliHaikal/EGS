import React, { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Activity, Archive, BookOpen, Coins, Medal, Radio, ShieldCheck, Swords, Table2, Users } from "lucide-react";
import { archiveApi, fmtDate, fmtMoney, tournamentsApi } from "../../api/coreApi";
import StatusBadge from "../../components/StatusBadge";
import { useAuth } from "../../context/AuthContext";
import { CountUp, Magnetic } from "../../components/fx";
import { GAME_LIST, GameMark, GameName, gameStyle } from "../../components/GameArt";
import { GOALS } from "../../content/blog";
import { PostCard, loadPosts } from "./BlogPage";

const FEATURES = [
  [Table2, "Points tables for battle royale", "PUBG Mobile and Free Fire are scored the way they are really played: placement plus kills across many games, with tie-breakers."],
  [Swords, "Brackets that build themselves", "Single and double elimination or round robin. Seed, generate, enter results, and winners advance automatically."],
  [Activity, "Live results and notifications", "Standings update for everyone the moment a result is entered, and teams are notified of every change."],
  [Archive, "A permanent record", "Past events keep full standings, awards and prizes, with credit to the organizers who shared them."],
  [Radio, "Streams on the event page", "Embed YouTube and Twitch streams next to the standings so fans watch and follow in one place."],
  [ShieldCheck, "Roles and audit trail", "Players, organizers and admins each see only what they need, and results are recorded, not overwritten."],
];

const SHOTS = [
  ["points", "Points table", "Live standings with WWCD, placement and kill points, ranked automatically."],
  ["games", "Games", "Add each game as it finishes, or type the final table afterwards for offline events."],
  ["archive", "Past results", "Champions, full placings and awards from real partner events."],
  ["tournaments", "Tournaments", "Browse, filter and register for events by game and status."],
];

function Scoreboard({ event }) {
  if (!event) return <div className="card board board-empty"><Table2 size={30} /><b>Results appear here</b><span className="muted small">Add a past event or finish a tournament to fill this board.</span></div>;
  const rows = (event.placings || []).slice(0, 6);
  const pts = rows.some((r) => r.total_points != null);
  return (
    <Link to={`/past-events/${event.id}`} className="card board" style={gameStyle(event.game)}>
      <div className="board-head">
        <span className="badge"><i className="dot dot-live" aria-hidden="true" /> Official result</span>
        <GameName game={event.game} size={15} />
      </div>
      <h3>{event.name}</h3>
      <span className="muted small">{event.organizer_name ? `Organized by ${event.organizer_name}` : "Partner event"}{event.event_date ? ` · ${new Date(event.event_date).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })}` : ""}</span>
      <table className="board-table">
        <thead><tr><th>#</th><th>Team</th>{pts && <><th>WWCD</th><th>Pts</th></>}</tr></thead>
        <tbody>{rows.map((r, i) => <tr key={r.id} className={i === 0 ? "first" : ""}><td>{i + 1}</td><td>{r.team_name}</td>{pts && <><td>{r.wwcd ?? "-"}</td><td><b>{r.total_points ?? "-"}</b></td></>}</tr>)}</tbody>
      </table>
      <span className="board-foot">Full standings →</span>
    </Link>
  );
}

export default function HomePage() {
  const { isAuthenticated, user, dashboardRoute } = useAuth();
  const [all, setAll] = useState(null);
  const [past, setPast] = useState([]);
  const [lead, setLead] = useState(null);
  const [posts, setPosts] = useState([]);
  const [tab, setTab] = useState(0);

  useEffect(() => {
    tournamentsApi.list({ page_size: 100 }).then((d) => setAll({ count: d.count, rows: d.results })).catch(() => setAll({ count: 0, rows: [] }));
    archiveApi.list({ page_size: 100 }).then((d) => {
      const rows = d.results || [];
      setPast(rows);
      const pick = rows.find((e) => e.event_type !== "SCRIM" && e.champion) || rows[0];
      if (pick) archiveApi.get(pick.id).then(setLead).catch(() => {});
    }).catch(() => {});
    loadPosts().then((p) => setPosts(p.filter((x) => x.kind !== "Preview").slice(0, 3))).catch(() => {});
  }, []);

  const rows = all?.rows || [];
  const upcoming = rows.filter((t) => t.status === "UPCOMING").slice(0, 4);
  const live = rows.filter((t) => t.status === "ONGOING");
  const orgs = useMemo(() => [...new Set(past.map((e) => e.organizer_name).filter(Boolean))], [past]);
  const prize = rows.reduce((a, t) => a + Number(t.prize_pool || 0), 0);
  const recent = past.filter((e) => e.id !== lead?.id).slice(0, 4);

  return (
    <div className="home">
      <section className="hero2">
        <div className="hero2-copy">
          <span className="kicker">Final year project · FUUAST Islamabad</span>
          <h1>Run, play and follow esports tournaments in one place.</h1>
          <p>EGS replaces spreadsheets and WhatsApp screenshots with brackets, points tables, live results and a permanent record of every event, built for the Pakistani gaming community.</p>
          <div className="row-gap">
            {isAuthenticated
              ? <Magnetic><Link to={dashboardRoute} className="btn btn-primary btn-lg">Go to {user.role.toLowerCase()} dashboard</Link></Magnetic>
              : <><Magnetic><Link to="/register" className="btn btn-primary btn-lg">Create free account</Link></Magnetic>
                  <Link to="/tournaments" className="btn btn-secondary btn-lg">Browse tournaments</Link></>}
          </div>
          <div className="hero2-games" aria-label="Supported games">
            {GAME_LIST.map((g) => <Link key={g.slug} to={`/games/${g.slug}`} className={g.soon ? "gchip soon" : "gchip"} style={gameStyle(g.name)} title={g.soon ? `${g.name} (coming soon)` : g.name}><GameMark game={g.name} size={18} />{g.name}</Link>)}
          </div>
        </div>
        <Scoreboard event={lead} />
      </section>

      <section className="statband" aria-label="EGS in numbers">
        <div><b><CountUp to={all?.count || 0} /></b><span>Tournaments on EGS</span></div>
        <div><b><CountUp to={past.length} /></b><span>Past events archived</span></div>
        <div><b><CountUp to={orgs.length} /></b><span>Partner organizers credited</span></div>
        <div><b><CountUp to={prize} prefix="Rs. " /></b><span>In prize pools</span></div>
        <div><b><CountUp to={340} suffix="+" /></b><span>Automated tests</span></div>
      </section>

      <section className="block" aria-labelledby="what">
        <div className="sec-head"><div><span className="kicker">What it does</span><h2 id="what">Everything an organizer needs, and everything a fan wants to see</h2></div></div>
        <div className="feature-grid">
          {FEATURES.map(([Icon, title, text]) => <div key={title} className="card feature"><span className="feature-icon"><Icon size={22} /></span><h3>{title}</h3><p>{text}</p></div>)}
        </div>
      </section>

      <section className="block" aria-labelledby="see">
        <div className="sec-head"><div><span className="kicker">See it in action</span><h2 id="see">Real screens from the running system</h2></div><span className="muted small">Demo data</span></div>
        <div className="shots card">
          <div className="shot-tabs" role="tablist">{SHOTS.map(([k, label], i) => <button key={k} role="tab" aria-selected={tab === i} className={tab === i ? "chip active" : "chip"} onClick={() => setTab(i)}>{label}</button>)}</div>
          <p className="muted shot-cap">{SHOTS[tab][2]}</p>
          <div className="shot-frame">
            <div className="shot-bar"><i /><i /><i /></div>
            <img className="shot shot-dark" src={`/showcase/${SHOTS[tab][0]}-dark.jpg`} alt={`${SHOTS[tab][1]} screen`} loading="lazy" />
            <img className="shot shot-light" src={`/showcase/${SHOTS[tab][0]}-light.jpg`} alt="" loading="lazy" />
          </div>
        </div>
      </section>

      {posts.length > 0 && (
        <section className="block" aria-labelledby="blog">
          <div className="sec-head"><div><span className="kicker">From the blog</span><h2 id="blog">Guides, recaps and previews</h2></div><Link to="/blog">All posts →</Link></div>
          <div className="post-grid">{posts.map((p) => <PostCard key={p.slug} p={p} />)}</div>
        </section>
      )}

      <section className="block story card" aria-labelledby="why">
        <div>
          <span className="kicker">Our goals</span>
          <h2 id="why">Why we built EGS</h2>
          <p className="story-lead">{GOALS.excerpt}</p>
          <ul className="story-list">
            <li><Medal size={18} /> Automate brackets, schedules, points tables and rankings.</li>
            <li><Table2 size={18} /> Fit how battle royale games are really scored and played offline.</li>
            <li><Archive size={18} /> Keep a permanent, public record of every event.</li>
            <li><ShieldCheck size={18} /> Make results transparent and prizes traceable.</li>
          </ul>
          <Link to={`/blog/${GOALS.slug}`} className="btn btn-secondary"><BookOpen size={16} /> Read the full story</Link>
        </div>
        <div className="story-side">
          <b>Built by</b><span>Ali Abdullah and Tasbeeha Talat</span>
          <b>Supervised by</b><span>Ms. Saba Asif</span>
          <b>Institution</b><span>Federal Urdu University of Arts, Sciences and Technology, Islamabad</span>
        </div>
      </section>

      {(upcoming.length > 0 || live.length > 0) && (
        <section className="block" aria-labelledby="now">
          <div className="sec-head"><div><span className="kicker">Happening now</span><h2 id="now">Live and upcoming events</h2></div><Link to="/tournaments">All tournaments →</Link></div>
          <div className="feed">
            {[...live, ...upcoming].slice(0, 5).map((t) => (
              <Link key={t.id} to={`/tournaments/${t.id}`} className="card post" style={gameStyle(t.game)}>
                <div className="post-img"><GameMark game={t.game} size={46} /></div>
                <div className="post-body">
                  <div className="post-meta"><StatusBadge status={t.status} /><GameName game={t.game} /><span>{t.status === "ONGOING" ? "Running now" : `Starts ${fmtDate(t.start_date)}`}</span></div>
                  <h3>{t.name}</h3>
                  <div className="post-foot">
                    {t.event_type !== "SCRIM" && <span><Coins size={14} style={{ verticalAlign: "-2px" }} /> <b>{fmtMoney(t.prize_pool)}</b></span>}
                    <span><Users size={14} style={{ verticalAlign: "-2px" }} /> <b>{t.registered_count}/{t.max_participants}</b> entries</span>
                    {t.event_type === "SCRIM" && <span className="badge badge-scrim">Scrim</span>}
                  </div>
                </div>
              </Link>))}
          </div>
        </section>
      )}

      {recent.length > 0 && (
        <section className="block" aria-labelledby="res">
          <div className="sec-head"><div><span className="kicker">Past events</span><h2 id="res">Recent results</h2></div><Link to="/past-events">All past events →</Link></div>
          <div className="recent-grid">
            {recent.map((e) => (
              <Link key={e.id} to={`/past-events/${e.id}`} className="card recent" style={gameStyle(e.game)}>
                <GameName game={e.game} size={14} />
                <b>{e.name}</b>
                <span className="muted small">{e.champion ? <>Champion <b>{e.champion}</b></> : "Results inside"}</span>
                {e.organizer_name && <span className="muted small">by {e.organizer_name}</span>}
              </Link>))}
          </div>
        </section>
      )}

      {orgs.length > 0 && (
        <section className="block credits-strip card" aria-labelledby="cred">
          <div><span className="kicker">Credits</span><h2 id="cred">With thanks to the organizers who shared their results</h2></div>
          <div className="tag-row">{orgs.map((o) => <span key={o} className="tag">{o}</span>)}</div>
          <Link to="/credits">Meet the contributors →</Link>
        </section>
      )}

      <section className="cta2">
        <h2>{isAuthenticated ? "Ready for your next match?" : "Ready to run or join your first event?"}</h2>
        <p>{isAuthenticated ? "Find an open tournament and register in a minute." : "Create a free account. Players join events and build teams, organizers host their own."}</p>
        <Link to={isAuthenticated ? "/tournaments" : "/register"} className="btn btn-primary btn-lg">{isAuthenticated ? "Find a tournament" : "Create free account"}</Link>
      </section>
    </div>
  );
}
