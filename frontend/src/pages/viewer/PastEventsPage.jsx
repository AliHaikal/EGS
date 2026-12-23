import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, Trophy } from "lucide-react";
import { GAMES, archiveApi, money } from "../../api/coreApi";
import { useAuth } from "../../context/AuthContext";
import { GameMark, GameName, gameStyle } from "../../components/GameArt";

/** Public archive of real results from events run outside EGS. */
export default function PastEventsPage() {
  const { user } = useAuth();
  const staff = user && ["ORGANIZER", "ADMIN"].includes(user.role);
  const [game, setGame] = useState("");
  const [kind, setKind] = useState("");
  const [search, setSearch] = useState("");
  const [rows, setRows] = useState(null);
  const [org, setOrg] = useState("");
  const [orgs, setOrgs] = useState([]);
  useEffect(() => { archiveApi.list({ page_size: 100 }).then((d) => setOrgs([...new Set((d.results || []).map((e) => e.organizer_name).filter(Boolean))])).catch(() => {}); }, []);
  const [error, setError] = useState("");

  useEffect(() => {
    const t = setTimeout(() => {
      archiveApi.list({ ...(game && { game }), ...(kind && { type: kind }), ...(search && { search }), page_size: 50 })
        .then((d) => { setRows(d.results); setError(""); }).catch(() => setError("Could not load past events."));
    }, 250);
    return () => clearTimeout(t);
  }, [game, kind, search]);

  return (
    <div className="form-stack" style={{ gap: 16 }}>
      <div className="row-gap" style={{ justifyContent: "space-between" }}>
        <header className="page-head">
          <span className="kicker">The archive</span>
          <h1 className="page-title">Past events</h1>
          <p className="muted" style={{ margin: 0, maxWidth: 640 }}>Official results from tournaments and scrims held by our partner organizations: champions, final placings and award winners. <Link to="/credits">See who contributed</Link>.</p>
        </header>
        {staff && <span className="row-gap"><Link className="btn btn-primary" to="/past-events/from-poster"><Plus size={16} /> Add from poster</Link><Link className="btn btn-secondary" to="/past-events/new">Type it in</Link></span>}
      </div>
      <div className="chips" style={{ margin: 0 }} role="group" aria-label="Event type">
        {[["", "All"], ["TOURNAMENT", "Tournaments"], ["SCRIM", "Scrims"]].map(([k, l]) => (
          <button key={k} type="button" className={kind === k ? "chip active" : "chip"} onClick={() => setKind(k)}>{l}</button>
        ))}
      </div>
      <div className="toolbar" style={{ margin: 0 }}>
        <input className="input" placeholder="Search by event name" value={search} onChange={(e) => setSearch(e.target.value)} aria-label="Search past events" />
        <select className="select" value={game} onChange={(e) => setGame(e.target.value)} aria-label="Game">
          <option value="">All games</option>{GAMES.map((g) => <option key={g}>{g}</option>)}
        </select>
        <select className="select" value={org} onChange={(e) => setOrg(e.target.value)} aria-label="Organizer">
          <option value="">All organizers</option>{orgs.map((o) => <option key={o}>{o}</option>)}
        </select>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {rows === null && !error && <div className="event-grid" aria-busy="true">{[0, 1, 2, 3, 4, 5].map((i) => <div key={i} className="card event-card"><div className="event-img skeleton" /><div className="event-body"><div className="skeleton" style={{ height: 18, width: "70%" }} /><div className="skeleton" style={{ height: 14, width: "50%" }} /></div></div>)}</div>}
      {rows && rows.length === 0 && (
        <div className="card empty"><Trophy size={28} /><h3>No past events yet</h3>
          <p className="muted">{staff ? "Add the first one to start the archive." : "Check back soon. Organizers are adding results."}</p></div>
      )}
      {rows && rows.length > 0 && (
        <div className="event-grid">
          {rows.filter((e) => !org || e.organizer_name === org).map((e) => (
            <Link key={e.id} to={`/past-events/${e.id}`} className="card event-card" style={gameStyle(e.game)}>
              <div className="event-img">{e.image ? <img src={e.image} alt="" loading="lazy" /> : <GameMark game={e.game} size={56} />}{e.champion && <span className="crown"><Trophy size={13} /> {e.champion}</span>}</div>
              <div className="event-body">
                <b>{e.name}</b>
                {e.event_type === "SCRIM" && <span className="badge badge-scrim">Scrim</span>}
                <span className="muted small"><GameName game={e.game} />{e.event_date ? ` · ${new Date(e.event_date).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })}` : ""}</span>
                {e.organizer_name && <span className="muted small">By {e.organizer_name}</span>}
                {e.champion && <span className="small">Champion: <b>{e.champion}</b></span>}
                {e.mvp && <span className="small">MVP: <b>{e.mvp}</b></span>}
                {e.prize_pool && <span className="pixel small">{money(e.prize_pool)}</span>}
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
