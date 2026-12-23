import React, { useEffect, useState } from "react";
import BackLink from "../../components/BackLink";
import { Link, Navigate, useParams } from "react-router-dom";
import { Shield, Trophy } from "lucide-react";
import { archiveApi, leaderboardApi, money, teamsApi, tournamentsApi } from "../../api/coreApi";
import StandingsTable from "../../components/StandingsTable";
import StatusBadge from "../../components/StatusBadge";
import TournamentCard from "../../components/TournamentCard";
import { ComingSoon, GameCover, GameMark, GameName, gameBySlug, gameStyle } from "../../components/GameArt";

const fmt = (d) => (d ? new Date(d).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }) : "");

/** Everything for one game: tournaments, rankings, teams and past results. */
export default function GameDetailPage() {
  const { slug } = useParams();
  const game = gameBySlug(slug);
  const [tours, setTours] = useState(null);
  const [teams, setTeams] = useState(null);
  const [past, setPast] = useState(null);
  const [board, setBoard] = useState(null);
  const [kind, setKind] = useState("player");

  useEffect(() => {
    if (!game) return;
    setTours(null); setTeams(null); setPast(null);
    tournamentsApi.list({ game: game.name, page_size: 100 }).then((d) => setTours(d.results || [])).catch(() => setTours([]));
    teamsApi.list({ game: game.name, status: "ACTIVE", page_size: 100 }).then((d) => setTeams({ count: d.count, rows: d.results || [] })).catch(() => setTeams({ count: 0, rows: [] }));
    archiveApi.list({ game: game.name, page_size: 6 }).then((d) => setPast({ count: d.count, rows: d.results || [] })).catch(() => setPast({ count: 0, rows: [] }));
  }, [slug]);

  useEffect(() => {
    if (!game) return;
    setBoard(null);
    leaderboardApi.get({ type: kind, game: game.name, period: "all" }).then(setBoard).catch(() => setBoard({ results: [] }));
  }, [slug, kind]);

  if (!game) return <Navigate to="/games" replace />;

  const live = (tours || []).filter((t) => t.status === "ONGOING");
  const upcoming = (tours || []).filter((t) => t.status === "UPCOMING");
  const done = (tours || []).filter((t) => t.status === "COMPLETED").slice(0, 3);
  const q = encodeURIComponent(game.name);

  return (
    <div className="form-stack" style={{ gap: 22 }}>
      <BackLink to="/games">All games</BackLink>

      <div className="detail-head card game-head" style={gameStyle(game.name)}>
        <GameCover game={game.name} />
        <GameMark game={game.name} size={132} className="head-mark" />
        <h1>{game.name}</h1>
        {game.soon && <div><ComingSoon /> <span className="muted small">We are focusing on PUBG Mobile first.</span></div>}
        <p className="muted" style={{ margin: 0 }}>{game.tag}</p>
      </div>

      <div className="stat-strip">
        <div><b className="pixel">{tours ? tours.length : "–"}</b><span>Tournaments</span></div>
        <div><b className="pixel">{tours ? live.length : "–"}</b><span>Running now</span></div>
        <div><b className="pixel">{tours ? upcoming.length : "–"}</b><span>Open for entry</span></div>
        <div><b className="pixel">{teams ? teams.count : "–"}</b><span>Active teams</span></div>
        <div><b className="pixel">{past ? past.count : "–"}</b><span>Past events</span></div>
      </div>

      {live.length > 0 && (
        <section aria-label="Running now">
          <h2 style={{ margin: "0 0 12px" }}>Running now</h2>
          <div className="cards">{live.map((t) => <TournamentCard key={t.id} t={t} />)}</div>
        </section>
      )}

      <section aria-label="Upcoming tournaments">
        <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 12 }}>
          <h2 style={{ margin: 0 }}>Upcoming tournaments</h2>
          <Link to={`/tournaments?search=${q}`}>All {game.name} tournaments →</Link>
        </div>
        {tours === null ? <div className="cards">{[0, 1, 2].map((i) => <div key={i} className="skeleton t-skel" />)}</div>
          : upcoming.length === 0 ? <div className="card muted">No upcoming {game.name} tournaments right now.</div>
          : <div className="cards">{upcoming.map((t) => <TournamentCard key={t.id} t={t} />)}</div>}
      </section>

      <section aria-label="Rankings">
        <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 12 }}>
          <h2 style={{ margin: 0 }}>{game.name} rankings</h2>
          <div className="chips" style={{ margin: 0 }}>
            {[["player", "Players"], ["team", "Teams"]].map(([k, l]) => (
              <button key={k} className={kind === k ? "chip active" : "chip"} onClick={() => setKind(k)}>{l}</button>
            ))}
          </div>
        </div>
        <div className="card">
          {board ? (board.pending || board.results.length > 0
            ? <StandingsTable rows={(board.results || []).slice(0, 10)} pending={board.pending} showTeam={kind === "player"} />
            : <p className="muted" style={{ margin: 0 }}>No ranked results for {game.name} yet.</p>)
            : <p className="muted" style={{ margin: 0 }}>Loading…</p>}
        </div>
      </section>

      <section aria-label="Teams">
        <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 12 }}>
          <h2 style={{ margin: 0 }}>Teams</h2>
          <Link to="/teams">All teams →</Link>
        </div>
        {teams === null ? <div className="cards">{[0, 1, 2].map((i) => <div key={i} className="skeleton t-skel" />)}</div>
          : teams.rows.length === 0 ? <div className="card muted">No active {game.name} teams yet.</div>
          : (
            <div className="cards">
              {teams.rows.slice(0, 6).map((t) => (
                <Link key={t.id} to={`/teams/${t.id}`} className="card" style={{ color: "inherit" }}>
                  <Shield size={22} color="currentColor" />
                  <h3 style={{ margin: "8px 0 4px" }}>{t.name}</h3>
                  <div className="row-gap"><StatusBadge status={t.status} />
                    <span className="muted small">👑 {t.captain_username} · {t.member_count} players</span></div>
                </Link>
              ))}
            </div>
          )}
      </section>

      {(done.length > 0 || (past && past.rows.length > 0)) && (
        <section aria-label="Results">
          <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 12 }}>
            <h2 style={{ margin: 0 }}>Recent results</h2>
            <Link to="/past-events">All past events →</Link>
          </div>
          {done.length > 0 && <div className="cards" style={{ marginBottom: 16 }}>{done.map((t) => <TournamentCard key={t.id} t={t} />)}</div>}
          {past && past.rows.length > 0 && (
            <div className="event-grid">
              {past.rows.slice(0, 3).map((e) => (
                <Link key={e.id} to={`/past-events/${e.id}`} className="card event-card">
                  <div className="event-img">{e.image ? <img src={e.image} alt="" loading="lazy" /> : <Trophy size={34} />}</div>
                  <div className="event-body">
                    <b>{e.name}</b>
                    {e.event_type === "SCRIM" && <span className="badge badge-scrim">Scrim</span>}
                    <span className="muted small"><GameName game={e.game} />{e.event_date ? ` · ${fmt(e.event_date)}` : ""}</span>
                    {e.champion && <span className="small">Champion: <b>{e.champion}</b></span>}
                    {e.prize_pool && <span className="pixel small">{money(e.prize_pool)}</span>}
                  </div>
                </Link>
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
