import React from "react";

export default function StandingsTable({ rows, pending, showTeam = false, royale = false }) {
  if (pending) return <p className="muted" style={{ margin: 0 }}>Standings Pending — results appear after the first match is played.</p>;
  return (
    <div className="table-wrap">
      <table className="table">
        <thead><tr><th>Rank</th><th>Name</th>{showTeam && <th>Team</th>}{royale ? <><th title="Chicken dinners">WWCD</th><th>Other</th></> : <><th>W</th><th>L</th></>}<th>Points</th></tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={`${r.id}-${r.rank}`}>
              <td><span className={`rank rank-${r.rank <= 3 ? r.rank : "n"}`}>{r.rank}</span></td>
              <td>{r.name}</td>{showTeam && <td className="muted">{r.team || "—"}</td>}
              <td>{r.wins}</td><td>{r.losses}</td><td><b>{r.points}</b></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
