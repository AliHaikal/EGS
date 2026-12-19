import React from "react";

/** Overall (or one day's) points table. Columns: each game, then wins, placement points, kill points, total. */
export default function RoyaleBoard({ data, day, onDay }) {
  if (!data) return <p className="muted" style={{ margin: 0 }}>Loading…</p>;
  const games = data.games.filter((g) => !g.is_summary && (!day || g.day === day));
  const played = data.games.length > 0;
  return (
    <div className="form-stack" style={{ gap: 12 }}>
      {data.days.length > 1 && (
        <div className="chips" role="group" aria-label="Day">
          <button type="button" className={!day ? "chip active" : "chip"} onClick={() => onDay(null)}>All days</button>
          {data.days.map((d) => (
            <button key={d} type="button" className={day === d ? "chip active" : "chip"} onClick={() => onDay(d)}>Day {d}</button>
          ))}
        </div>
      )}
      {!played ? <p className="muted" style={{ margin: 0 }}>No games yet. The table fills in as soon as the first game is posted.</p> : (
        <div className="table-wrap">
          <table className="table royale-table">
            <thead>
              <tr>
                <th>#</th><th>Team</th>
                {games.map((g) => <th key={g.number} className="num" title={g.map_name || undefined}>G{g.number}</th>)}
                <th className="num" title="Winner winner chicken dinner: games won">WWCD</th>
                <th className="num">Place pts</th><th className="num">Kill pts</th><th className="num">Total</th>
              </tr>
            </thead>
            <tbody>
              {data.standings.map((r) => (
                <tr key={r.registration} className={r.rank <= 3 && r.games ? `rank-${r.rank}` : ""}>
                  <td><b className="pixel">{r.rank}</b></td>
                  <td>{r.name}</td>
                  {games.map((g) => {
                    const c = r.per_game.find((x) => x.game === g.number);
                    return <td key={g.number} className="num">{c ? <>{c.points}<small className="muted"> #{c.placement}·{c.kills}k</small></> : <span className="muted">–</span>}</td>;
                  })}
                  <td className="num">{r.wwcd}</td>
                  <td className="num">{r.placement_points}</td>
                  <td className="num">{r.kill_points}</td>
                  <td className="num"><b className="pixel">{r.total}</b></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="muted small" style={{ margin: 0 }}>
        Each cell: points, then finishing place and kills. Ties are broken by most game wins, then placement points, then kill points, then the better finish in the last game.
      </p>
    </div>
  );
}
