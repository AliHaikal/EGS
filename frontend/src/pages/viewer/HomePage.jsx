import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronsDown, Gamepad2, ShieldCheck, Trophy, Tv } from "lucide-react";
import { archiveApi, fmtMoney, leaderboardApi, tournamentsApi } from "../../api/coreApi";
import TournamentCard from "../../components/TournamentCard";
import { useAuth } from "../../context/AuthContext";
import { CountUp, Magnetic, ShinyText, SplitText, useSpotlight } from "../../components/fx";
import { GameCover, GameMark, GameName, gameMeta, gameStyle } from "../../components/GameArt";

const GAMES = [
  { name: "PUBG Mobile", tag: "Battle Royale Squads" },
  { name: "Free Fire", tag: "Mobile Clash" },
  { name: "Valorant", tag: "5v5 Tactical FPS" },
  { name: "COD Mobile", tag: "Multiplayer & BR" },
];

export default function HomePage() {
  const { isAuthenticated, user, dashboardRoute } = useAuth();
  const [upcoming, setUpcoming] = useState([]);
  const [all, setAll] = useState(null);
  const [fame, setFame] = useState([]);
  const [past, setPast] = useState([]);
  const spot = useSpotlight();

  useEffect(() => {
    tournamentsApi.list({ status: "UPCOMING", page_size: 3 }).then((d) => setUpcoming(d.results)).catch(() => {});
    archiveApi.list({ page_size: 3 }).then((d) => setPast(d.results || [])).catch(() => {});
    leaderboardApi.get({ type: "player", period: "all", game: "PUBG Mobile" }).then((d) => setFame(d && !d.pending ? d.results.slice(0, 3) : [])).catch(() => {});
    tournamentsApi.list({ page_size: 100 }).then((d) => setAll({ count: d.count, rows: d.results })).catch(() => {});
  }, []);

  return (
    <div className="form-stack" style={{ gap: 24 }}>
      <section className="hero hero-fx" {...spot}>
        <div className="hero-bg" aria-hidden="true"><i className="blob b1" /><i className="blob b2" /><i className="grid" /><i className="spot" /></div>
        <span className="badge">Pakistan esports, in one place</span>
        <h1 className="page-title">
          <SplitText text="Esport Gaming System" /> <ShinyText>(EGS)</ShinyText>
        </h1>
        <p style={{ lineHeight: 1.6, fontSize: "1.08rem" }}>
          Centralized tournament management for local and regional Pakistani gaming communities:
          automated brackets, verified match results, live leaderboards, prize pools, and embedded
          YouTube, Twitch &amp; Streamlabs broadcasts.
        </p>

        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginTop: 18 }}>
          {isAuthenticated ? (
            <Magnetic><Link to={dashboardRoute} className="btn btn-primary">
              Go to {user.role} Dashboard
            </Link></Magnetic>
          ) : (
            <>
              <Magnetic><Link to="/register" className="btn btn-primary">
                Create Account
              </Link></Magnetic>
              <Magnetic><Link to="/login" className="btn btn-secondary">
                Sign In
              </Link></Magnetic>
            </>
          )}
        </div>
        <a href="#upcoming" className="scroll-cue" aria-label="Scroll to upcoming tournaments">See what is on <ChevronsDown size={20} /></a>
      </section>

      {all && (() => {
        const rows = all.rows; const live = rows.filter((t) => t.status === "ONGOING");
        const prize = rows.reduce((a, t) => a + Number(t.prize_pool || 0), 0);
        return (
          <>
            <section className="stat-strip" aria-label="EGS at a glance">
              <div><b className="pixel"><CountUp to={all.count} /></b><span>Tournaments hosted</span></div>
              <div><b className="pixel"><CountUp to={live.length} /></b><span>Running now</span></div>
              <div><b className="pixel"><CountUp to={rows.filter((t) => t.status === "UPCOMING").length} /></b><span>Open for entry</span></div>
              <div><b className="pixel"><CountUp to={prize} prefix="Rs. " /></b><span>In prize pools</span></div>
            </section>
            {live.length > 0 && (
              <section className="live-strip" aria-label="Running now">
                <span className="live-strip-label"><i className="dot dot-live" aria-hidden="true" />Running now</span>
                {live.slice(0, 4).map((t) => <Link key={t.id} to={`/tournaments/${t.id}`} className="live-chip">{t.name}<small>{t.game}</small></Link>)}
              </section>
            )}
          </>
        );
      })()}

      {upcoming.length > 0 && (
        <section>
          <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 12 }}>
            <h2 id="upcoming" style={{ margin: 0 }}>Upcoming tournaments</h2>
            <Link to="/tournaments">View all →</Link>
          </div>
          <div className="cards">{upcoming.map((t) => <TournamentCard key={t.id} t={t} />)}</div>
        </section>
      )}

      {all && (() => {
        const top = [...all.rows].filter((t) => t.status !== "CANCELLED").sort((x, y) => Number(y.prize_pool) - Number(x.prize_pool)).slice(0, 3);
        return top.length > 0 && (
          <section aria-label="Biggest prize pools">
            <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 12 }}>
              <h2 style={{ margin: 0 }}>Biggest prize pools</h2><Link to="/tournaments">See all events →</Link>
            </div>
            <div className="prize-tiers">
              {top.map((t, i) => (
                <Link key={t.id} to={`/tournaments/${t.id}`} className={i === 0 ? "prize-tier top" : "prize-tier"}>
                  <span className="muted small"><GameName game={t.game} /></span>
                  <b className="pixel">{fmtMoney(t.prize_pool)}</b>
                  <span>{t.name}</span>
                </Link>
              ))}
            </div>
          </section>
        );
      })()}

      {past.length > 0 && (
        <section aria-label="Past events">
          <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 12 }}>
            <h2 style={{ margin: 0 }}>Recent results</h2><Link to="/past-events">All past events →</Link>
          </div>
          <div className="event-grid">
            {past.map((e) => (
              <Link key={e.id} to={`/past-events/${e.id}`} className="card event-card">
                <div className="event-img">{e.image ? <img src={e.image} alt="" loading="lazy" /> : null}</div>
                <div className="event-body"><b>{e.name}</b>{e.event_type === "SCRIM" && <span className="badge badge-scrim">Scrim</span>}<span className="muted small"><GameName game={e.game} /></span>
                  {e.champion && <span className="small">Champion: <b>{e.champion}</b></span>}
                  {e.mvp && <span className="small">MVP: <b>{e.mvp}</b></span>}</div>
              </Link>))}
          </div>
        </section>
      )}

      {fame.length > 0 && (
        <section aria-label="Hall of fame">
          <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 12 }}>
            <h2 style={{ margin: 0 }}>Hall of fame: PUBG Mobile</h2><Link to="/leaderboard?game=PUBG%20Mobile">Full leaderboard →</Link>
          </div>
          <div className="podium">
            {fame.map((r) => <div key={r.id} className={`podium-card p${r.rank}`}><span className="medal">#{r.rank}</span><b>{r.name}</b><span className="muted small">{r.points} pts</span></div>)}
          </div>
        </section>
      )}

      <section aria-label="Games">
        <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 12 }}>
          <h2 style={{ margin: 0 }}>Games we run</h2><Link to="/games">All games →</Link>
        </div>
        <div className="grid-4">
          {GAMES.map((g, i) => (
            <Link key={g.name} to={`/games/${gameMeta(g.name)?.slug || ""}`} className={`game-tile art-${i % 4}`} style={gameStyle(g.name)}>
              <GameCover game={g.name} />
              <GameMark game={g.name} size={64} className="game-glyph" />
              <h3>{g.name}</h3>
              <p>{g.tag}</p>
            </Link>
          ))}
        </div>
      </section>

      <section className="grid-2">
        <div className="card">
          <Trophy size={22} color="currentColor" />
          <h3 style={{ margin: "10px 0 6px" }}>Automated Brackets &amp; Standings</h3>
          <p className="muted" style={{ margin: 0, fontSize: "0.9rem" }}>
            Single elimination, double elimination and round robin. Brackets and leaderboards update
            the moment an organizer enters a result.
          </p>
        </div>
        <div className="card">
          <Tv size={22} color="currentColor" />
          <h3 style={{ margin: "10px 0 6px" }}>Live Stream Hub &amp; RBAC Security</h3>
          <p className="muted" style={{ margin: 0, fontSize: "0.9rem" }}>
            <ShieldCheck size={14} style={{ verticalAlign: "-2px", marginRight: 5 }} />
            Watch matches on YouTube or Twitch inside the tournament page. Every role only sees
            what it needs, and passwords are stored securely.
          </p>
        </div>
      </section>

      <section className="cta-band">
        <div>
          <h2>{isAuthenticated ? "Ready for your next match?" : "Ready to compete?"}</h2>
          <p>{isAuthenticated ? "Find an open tournament and register in a minute." : "Create a free account to join tournaments, build a team or host your own."}</p>
        </div>
        <Magnetic>
          {isAuthenticated
            ? <Link to="/tournaments" className="btn btn-primary">Find a tournament</Link>
            : <Link to="/register" className="btn btn-primary">Create your account</Link>}
        </Magnetic>
      </section>
    </div>
  );
}
