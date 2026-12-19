import React from "react";
import { Pencil, Trash2 } from "lucide-react";

/** Every game played, newest first, with each team's place, kills and points. */
export default function RoyaleGames({ data, canManage, onEdit, onDelete }) {
  if (!data) return <p className="muted" style={{ margin: 0 }}>Loading…</p>;
  if (data.final_table) return <div className="card"><p className="muted" style={{ margin: 0 }}>The organizer typed in the final table for this event, so there are no separate games. See the Points table tab.</p></div>;
  if (!data.games.length) return <div className="card"><p className="muted" style={{ margin: 0 }}>No games have been posted yet.</p></div>;
  return (
    <div className="form-stack" style={{ gap: 14 }}>
      {[...data.games].reverse().map((g) => (
        <section key={g.number} className="card" aria-label={`Game ${g.number}`}>
          <div className="row-gap" style={{ justifyContent: "space-between" }}>
            <h3 style={{ margin: 0 }}>Game {g.number} <span className="muted small">· Day {g.day}{g.map_name ? ` · ${g.map_name}` : ""}</span></h3>
            {canManage && (
              <span className="row-gap">
                <button className="btn btn-ghost btn-sm" onClick={() => onEdit(g)}><Pencil size={14} /> Correct</button>
                <button className="btn btn-ghost btn-sm" onClick={() => onDelete(g)} aria-label={`Delete game ${g.number}`}><Trash2 size={14} /></button>
              </span>
            )}
          </div>
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>Place</th><th>Team</th><th className="num">Kills</th><th className="num">Points</th></tr></thead>
              <tbody>
                {[...g.results].sort((a, b) => a.placement - b.placement).map((r) => (
                  <tr key={r.registration}><td><b className="pixel">#{r.placement}</b></td><td>{r.name}</td>
                    <td className="num">{r.kills}</td>
                    <td className="num"><b>{r.total}</b> <small className="muted">({r.placement_points}+{r.kill_points})</small></td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ))}
    </div>
  );
}
