import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Coins, Users } from "lucide-react";
import { archiveApi, fmtDate, fmtMoney, tournamentsApi } from "../../api/coreApi";
import StatusBadge from "../../components/StatusBadge";
import { useAuth } from "../../context/AuthContext";
import { CountUp, Magnetic } from "../../components/fx";
import { GAME_LIST, GameCover, GameMark, GameName, gameStyle } from "../../components/GameArt";


export default function HomePage() {
  const { isAuthenticated, user, dashboardRoute } = useAuth();
  const [upcoming, setUpcoming] = useState([]);
  const [all, setAll] = useState(null);
  const [fame, setFame] = useState([]);
  const [past, setPast] = useState([]);

  useEffect(() => {
    tournamentsApi.list({ status: "UPCOMING", page_size: 6 }).then((d) => setUpcoming(d.results)).catch(() => {});
    archiveApi.list({ page_size: 5 }).then((d) => setPast(d.results || [])).catch(() => {});
    tournamentsApi.list({ page_size: 100 }).then((d) => setAll({ count: d.count, rows: d.results })).catch(() => {});
  }, []);

  const rows = all?.rows || [];
  const live = rows.filter((t) => t.status === "ONGOING");
  const prize = rows.reduce((a, t) => a + Number(t.prize_pool || 0), 0);
  const top = [...rows].filter((t) => t.status !== "CANCELLED" && t.event_type !== "SCRIM").sort((x, y) => Number(y.prize_pool) - Number(x.prize_pool)).slice(0, 4);
  const feature = past[0];
  const rest = past.slice(1);

  return (
    <div className="form-stack" style={{ gap: 22 }}>
      <section className="card mag-hero">
        <div className="mag-hero-copy">
          <span className="badge" style={{ alignSelf: "flex-start" }}>Pakistan esports, in one place</span>
          <h1 className="page-title">Esport Gaming System</h1>
          <p>Run and follow local esports: brackets and points tables that update as results come in, prize pools, past results and live streams.</p>
          <div className="row-gap" style={{ marginTop: 6 }}>
            {isAuthenticated
              ? <Magnetic><Link to={dashboardRoute} className="btn btn-primary">Go to {user.role} dashboard</Link></Magnetic>
              : <><Magnetic><Link to="/register" className="btn btn-primary">Create account</Link></Magnetic>
                  <Link to="/tournaments" className="btn btn-secondary">Browse tournaments</Link></>}
          </div>
        </div>
        {feature ? (
          <Link to={`/past-events/${feature.id}`} className="mag-hero-feature">
            {feature.image && <img src={feature.image} alt="" />}
            <span className="badge" style={{ alignSelf: "flex-start" }}>Latest result</span>
            <h3>{feature.name}</h3>
            <span className="small">{feature.champion ? <>Champion: <b>{feature.champion}</b></> : <GameName game={feature.game} />}</span>
          </Link>
        ) : (
          <div className="mag-hero-feature"><span className="badge" style={{ alignSelf: "flex-start" }}>Welcome</span><h3>Your first event starts here</h3></div>
        )}
      </section>

      <div className="mag">
        <div className="mag-main">
          {upcoming.length > 0 && (
            <section aria-label="Upcoming tournaments">
              <div className="sec-head"><h2 id="upcoming">Upcoming</h2><Link to="/tournaments">All tournaments →</Link></div>
              <div className="feed">
                {upcoming.map((t) => (
                  <Link key={t.id} to={`/tournaments/${t.id}`} className="card post" style={gameStyle(t.game)}>
                    <div className="post-img"><GameCover game={t.game} /><GameMark game={t.game} size={44} /></div>
                    <div className="post-body">
                      <div className="post-meta"><StatusBadge status={t.status} /><GameName game={t.game} /><span>Starts {fmtDate(t.start_date)}</span></div>
                      <h3>{t.name}</h3>
                      {t.description && <p className="post-excerpt">{t.description}</p>}
                      <div className="post-foot">
                        {t.event_type !== "SCRIM" && <span><Coins size={14} style={{ verticalAlign: "-2px" }} /> <b>{fmtMoney(t.prize_pool)}</b></span>}
                        <span><Users size={14} style={{ verticalAlign: "-2px" }} /> <b>{t.registered_count}/{t.max_participants}</b> teams</span>
                        {t.event_type === "SCRIM" && <span className="badge badge-scrim">Scrim</span>}
                      </div>
                    </div>
                  </Link>
                ))}
              </div>
            </section>
          )}

          {rest.length > 0 && (
            <section aria-label="Recent results">
              <div className="sec-head"><h2>Recent results</h2><Link to="/past-events">All past events →</Link></div>
              <div className="feed">
                {rest.map((e) => (
                  <Link key={e.id} to={`/past-events/${e.id}`} className="card post">
                    <div className="post-img">{e.image ? <img src={e.image} alt="" loading="lazy" /> : <GameMark game={e.game} size={44} />}</div>
                    <div className="post-body">
                      <div className="post-meta"><GameName game={e.game} />{e.event_type === "SCRIM" && <span className="badge badge-scrim">Scrim</span>}{e.event_date && <span>{fmtDate(e.event_date)}</span>}</div>
                      <h3>{e.name}</h3>
                      <p className="post-excerpt">{e.organizer_name ? `Organized by ${e.organizer_name}. ` : ""}Full standings and awards inside.</p>
                      <div className="post-foot">
                        {e.champion && <span>Champion <b>{e.champion}</b></span>}
                        {e.mvp && <span>MVP <b>{e.mvp}</b></span>}
                        {e.prize_pool && <span>Prize <b>{fmtMoney(e.prize_pool)}</b></span>}
                      </div>
                    </div>
                  </Link>))}
              </div>
            </section>
          )}
        </div>

        <aside className="mag-side" aria-label="At a glance">
          <div className="card side-card">
            <h3>EGS at a glance</h3>
            <div className="side-stats">
              <div><b><CountUp to={all?.count || 0} /></b><span>Tournaments</span></div>
              <div><b><CountUp to={live.length} /></b><span>Running now</span></div>
              <div><b><CountUp to={rows.filter((t) => t.status === "UPCOMING").length} /></b><span>Open for entry</span></div>
              <div><b><CountUp to={prize} prefix="Rs. " /></b><span>In prizes</span></div>
            </div>
          </div>
          {live.length > 0 && (
            <div className="card side-card">
              <h3><i className="dot dot-live" aria-hidden="true" /> Running now</h3>
              <ul className="side-list">{live.slice(0, 4).map((t) => <li key={t.id}><Link to={`/tournaments/${t.id}`}>{t.name}<small>{t.game}</small></Link></li>)}</ul>
            </div>
          )}
          {top.length > 0 && (
            <div className="card side-card">
              <h3>Biggest prize pools</h3>
              <ul className="side-list">{top.map((t) => <li key={t.id}><Link to={`/tournaments/${t.id}`}>{t.name}<small>{fmtMoney(t.prize_pool)}</small></Link></li>)}</ul>
            </div>
          )}
          <div className="card side-card">
            <h3>Games</h3>
            <div className="tag-row">{GAME_LIST.map((g) => <Link key={g.name} to={`/games/${g.slug}`} className={g.soon ? "tag soon" : "tag"}>{g.name}{g.soon ? " (soon)" : ""}</Link>)}</div>
          </div>
          <div className="card side-card">
            <h3>{isAuthenticated ? "Ready for your next match?" : "Ready to compete?"}</h3>
            <p className="muted small" style={{ margin: "0 0 12px" }}>{isAuthenticated ? "Find an open tournament and register in a minute." : "Create a free account to join tournaments, build a team or host your own."}</p>
            <Link to={isAuthenticated ? "/tournaments" : "/register"} className="btn btn-primary btn-sm">{isAuthenticated ? "Find a tournament" : "Create account"}</Link>
          </div>
        </aside>
      </div>
    </div>
  );
}
