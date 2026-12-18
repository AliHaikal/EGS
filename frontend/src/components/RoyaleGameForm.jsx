import React, { useMemo, useState } from "react";
import { extractApiErrors } from "../api/authApi";
import { gamePoints, royaleApi } from "../api/coreApi";

const MAPS = ["Erangel", "Miramar", "Sanhok", "Vikendi", "Livik", "Rondo"];

/** Enter (or correct) the result of ONE game: every team's finishing place and kills. Points are worked out as you type. */
export default function RoyaleGameForm({ tournament, data, game, onSaved, onCancel }) {
  const scrim = tournament.event_type === "SCRIM";
  const lastDay = data.games.length ? data.games[data.games.length - 1].day : 1;
  const [day, setDay] = useState(game ? game.day : scrim ? 1 : lastDay);
  const [map, setMap] = useState(game?.map_name || "");
  const [rows, setRows] = useState(() => Object.fromEntries(data.teams.map((t) => {
    const r = game?.results.find((x) => x.registration === t.registration);
    return [t.registration, { placement: r ? String(r.placement) : "", kills: r ? String(r.kills) : "" }];
  })));
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const n = data.teams.length;
  const number = game ? game.number : data.games.length + 1;

  const problems = useMemo(() => {
    const used = {};
    Object.values(rows).forEach((r) => { if (r.placement !== "") used[r.placement] = (used[r.placement] || 0) + 1; });
    const dupes = Object.keys(used).filter((p) => used[p] > 1);
    const missing = Object.values(rows).filter((r) => r.placement === "").length;
    const range = Object.values(rows).some((r) => r.placement !== "" && (Number(r.placement) < 1 || Number(r.placement) > n));
    return { dupes, missing, range };
  }, [rows, n]);
  const ready = !problems.dupes.length && !problems.missing && !problems.range;

  const set = (id, k, v) => setRows({ ...rows, [id]: { ...rows[id], [k]: v.replace(/\D/g, "").slice(0, 2) } });

  const submit = async (e) => {
    e.preventDefault();
    setError(""); setBusy(true);
    const body = { day: Number(day), map_name: map, results: data.teams.map((t) => ({
      registration: t.registration, placement: Number(rows[t.registration].placement), kills: Number(rows[t.registration].kills || 0) })) };
    try {
      if (game) await royaleApi.updateGame(tournament.id, game.number, body);
      else await royaleApi.addGame(tournament.id, body);
      onSaved(game ? `Game ${number} corrected.` : `Game ${number} saved. The points table is updated.`);
    } catch (err) {
      const p = extractApiErrors(err);
      setError(p.fields.results || p.fields.day || p.general);
    } finally { setBusy(false); }
  };

  return (
    <form className="card form-stack" onSubmit={submit} aria-label={game ? `Correct game ${number}` : `Add game ${number}`}>
      <h3 style={{ margin: 0 }}>{game ? `Correct game ${number}` : `Add results for game ${number}`}</h3>
      {error && <div className="alert alert-error">{error}</div>}
      <div className="two-col">
        <div className="form-group"><label className="form-label" htmlFor="rg-day">Day</label>
          <input id="rg-day" className="input" type="number" min="1" max="30" value={day} disabled={scrim}
            onChange={(e) => setDay(e.target.value)} />
          {scrim && <span className="muted small">A scrim runs on one day.</span>}</div>
        <div className="form-group"><label className="form-label" htmlFor="rg-map">Map (optional)</label>
          <input id="rg-map" className="input" list="rg-maps" value={map} onChange={(e) => setMap(e.target.value)} maxLength={40} />
          <datalist id="rg-maps">{MAPS.map((m) => <option key={m} value={m} />)}</datalist></div>
      </div>
      <div className="table-wrap">
        <table className="table">
          <thead><tr><th>Team</th><th>Place (1–{n})</th><th>Kills</th><th className="num">Points</th></tr></thead>
          <tbody>
            {data.teams.map((t) => {
              const r = rows[t.registration];
              const dupe = r.placement !== "" && problems.dupes.includes(r.placement);
              return (
                <tr key={t.registration}>
                  <td>{t.name}</td>
                  <td><input className={dupe ? "input input-error" : "input"} inputMode="numeric" style={{ width: 80 }} aria-label={`Place for ${t.name}`}
                    value={r.placement} onChange={(e) => set(t.registration, "placement", e.target.value)} /></td>
                  <td><input className="input" inputMode="numeric" style={{ width: 80 }} aria-label={`Kills for ${t.name}`}
                    value={r.kills} placeholder="0" onChange={(e) => set(t.registration, "kills", e.target.value)} /></td>
                  <td className="num"><b className="pixel">{r.placement === "" ? "–" : gamePoints(data.placement_points, data.kill_points, r.placement, r.kills)}</b></td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {!ready && (
        <p className="muted small" style={{ margin: 0 }} role="status">
          {problems.dupes.length ? `Place ${problems.dupes.join(", ")} is given to more than one team. ` : ""}
          {problems.range ? `Places must be from 1 to ${n}. ` : ""}
          {problems.missing ? `${problems.missing} of ${n} teams still need a place.` : ""}
        </p>
      )}
      <div className="row-gap">
        <button className="btn btn-primary" disabled={busy || !ready}>{busy ? "Saving…" : game ? "Save correction" : `Save game ${number}`}</button>
        <button type="button" className="btn btn-ghost" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}
