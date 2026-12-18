import React from "react";

const PLACES = 16;

/** Edit the points for each finishing place and the points per kill (battle royale events). */
export default function PointsEditor({ table, kill, onChange, disabled }) {
  const set = (place, v) => onChange({ table: { ...table, [place]: v === "" ? "" : Math.max(0, Math.min(100, Number(v))) }, kill });
  return (
    <fieldset className="points-editor" disabled={disabled}>
      <legend>Points per game</legend>
      <p className="muted small" style={{ margin: "0 0 10px" }}>
        Every game, a team earns the points for where it finishes plus points for each kill. Places left at 0 earn nothing.
      </p>
      <div className="points-grid">
        {Array.from({ length: PLACES }, (_, i) => i + 1).map((p) => (
          <label key={p} className="points-cell">
            <span className="small muted">{p === 1 ? "1st (WWCD)" : `#${p}`}</span>
            <input className="input" type="number" min="0" max="100" aria-label={`Points for place ${p}`}
              value={table[p] ?? 0} onChange={(e) => set(p, e.target.value)} />
          </label>
        ))}
      </div>
      <label className="points-cell" style={{ maxWidth: 160, marginTop: 10 }}>
        <span className="small muted">Points per kill</span>
        <input className="input" type="number" min="0" max="10" aria-label="Points per kill" value={kill}
          onChange={(e) => onChange({ table, kill: e.target.value === "" ? "" : Math.max(0, Math.min(10, Number(e.target.value))) })} />
      </label>
    </fieldset>
  );
}
