import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { GAMES, isBattleRoyale, leaderboardApi } from "../../api/coreApi";
import StandingsTable from "../../components/StandingsTable";

const PERIODS = [["all", "All time"], ["30d", "Last 30 days"], ["7d", "Last 7 days"]];

/** Public leaderboards with filters (SRS-87, SRS-90..92, UC-18). */
export default function LeaderboardPage() {
  const [kind, setKind] = useState("player");
  // One leaderboard per game: points from different games are never mixed.
  const [sp, setSp] = useSearchParams();
  const game = GAMES.includes(sp.get("game")) ? sp.get("game") : GAMES[0];
  const setGame = (g) => setSp({ game: g }, { replace: true });
  const br = isBattleRoyale(game);
  const [period, setPeriod] = useState("all");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const params = { type: kind, period, game };
    leaderboardApi.get(params).then((d) => { setData(d); setError(""); })
      .catch(() => setError("Could not load the leaderboard."));
  }, [kind, game, period]);

  const top = data && !data.pending ? data.results.slice(0, 3) : [];
  return (
    <div className="form-stack" style={{ gap: 16 }}>
      <div>
        <h1 className="page-title">Leaderboard</h1>
        <p className="muted" style={{ marginBottom: 0 }}>{br ? "Chicken dinners (1st place in a game) give 3 points; top-3 finishers in an event earn bonus points." : "Wins give 3 points; top-3 finishers earn bonus points."} Each game has its own ranking.</p>
      </div>
      <div className="chips" style={{ margin: 0 }} role="tablist" aria-label="Game">
        {GAMES.map((g) => <button key={g} role="tab" aria-selected={g === game} className={g === game ? "chip active" : "chip"} onClick={() => setGame(g)}>{g}</button>)}
      </div>
      <div className="toolbar" style={{ margin: 0 }}>
        <div className="chips" style={{ margin: 0 }}>
          {[["player", "Players"], ["team", "Teams"]].map(([k, l]) => (
            <button key={k} className={kind === k ? "chip active" : "chip"} onClick={() => setKind(k)}>{l}</button>
          ))}
        </div>
        <select className="select" value={period} onChange={(e) => setPeriod(e.target.value)} aria-label="Period">
          {PERIODS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
        </select>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {top.length > 0 && (
        <div className="podium">
          {top.map((r) => (
            <div key={r.id} className={`podium-card p${r.rank}`}><span className="medal">#{r.rank}</span><b>{r.name}</b><span className="muted small">{r.points} pts</span></div>
          ))}
        </div>
      )}
      <div className="card">
        {data ? <StandingsTable rows={data.results} pending={data.pending} showTeam={kind === "player"} royale={br} /> : <p className="muted" style={{ margin: 0 }}>Loading…</p>}
      </div>
    </div>
  );
}
