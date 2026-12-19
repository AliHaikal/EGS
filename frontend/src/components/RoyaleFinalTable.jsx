import React, { useState } from "react";
import { extractApiErrors } from "../api/authApi";
import { royaleApi } from "../api/coreApi";

const COLS = [["games", "Games"], ["wwcd", "WWCD"], ["placement_points", "Place pts"], ["kill_points", "Kill pts"], ["total", "Total"]];

/** Offline events: type every team's totals once. Ranks come from the totals. */
export default function RoyaleFinalTable({ tournament, data, onSaved, onCancel }) {
  const existing = data.final_table ? Object.fromEntries(data.standings.map((r) => [r.registration, r])) : {};
  const [rows, setRows] = useState(() => Object.fromEntries(data.teams.map((t) => {
    const r = existing[t.registration];
    return [t.registration, r ? { games: r.games, wwcd: r.wwcd, placement_points: r.placement_points, kill_points: r.kill_points, total: r.total } : { games: "", wwcd: "", placement_points: "", kill_points: "", total: "" }];
  })));
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (id, k, v) => setRows({ ...rows, [id]: { ...rows[id], [k]: v } });
  const n = (v, d) => (v === "" || v == null ? d : Number(v));
  const sum = (r) => n(r.placement_points, 0) + n(r.kill_points, 0);

  const save = async (finish) => {
    setBusy(true); setError("");
    try {
      const results = data.teams.map((t) => {
        const r = rows[t.registration];
        return { registration: t.registration, games: n(r.games, 1), wwcd: n(r.wwcd, 0), placement_points: n(r.placement_points, 0), kill_points: n(r.kill_points, 0), ...(r.total !== "" && { total: Number(r.total) }) };
      });
      const res = await royaleApi.saveFinalTable(tournament.id, { results, finish });
      onSaved(res.message);
    } catch (er) {
      const x = extractApiErrors(er);
      setError(er.response?.data?.results?.[0] || x.general || Object.values(x.fields || {}).flat().join(" ") || "Could not save the table.");
    } finally { setBusy(false); }
  };

  return (
    <section className="card form-stack" aria-label="Final table">
      <h3 style={{ margin: 0 }}>Type the final results</h3>
      <p className="muted" style={{ margin: 0 }}>
        For an event that was played offline or has already finished. Enter each team's totals. Leave Total empty to use Place pts + Kill pts.
        Teams are ranked by Total, then WWCD, Place pts and Kill pts.
      </p>
      {error && <div className="alert alert-error" role="alert">{error}</div>}
      <div className="table-wrap"><table className="table">
        <thead><tr><th>Team</th>{COLS.map(([, l]) => <th key={l}>{l}</th>)}</tr></thead>
        <tbody>{data.teams.map((t) => (
          <tr key={t.registration}>
            <td>{t.name}</td>
            {COLS.map(([k, l]) => (
              <td key={k}><input className="input" type="number" min="0" style={{ width: 84 }} aria-label={`${l} for ${t.name}`}
                placeholder={k === "total" ? String(sum(rows[t.registration])) : k === "games" ? "1" : "0"}
                value={rows[t.registration][k]} onChange={(e) => set(t.registration, k, e.target.value)} /></td>
            ))}
          </tr>))}</tbody>
      </table></div>
      <div className="row-gap">
        <button className="btn btn-secondary" onClick={() => save(false)} disabled={busy}>Save table</button>
        <button className="btn btn-primary" onClick={() => save(true)} disabled={busy}>Save and finish event</button>
        <button className="btn btn-ghost" onClick={onCancel} disabled={busy}>Cancel</button>
      </div>
    </section>
  );
}
