import React, { useEffect, useState } from "react";
import { extractApiErrors } from "../api/authApi";
import { fmtMoney, prizesApi } from "../api/coreApi";
import HelpTooltip from "./HelpTooltip";

/** Prize distribution editor with live 100% check (SRS-106, SRS-107). */
export default function PrizeEditor({ tournamentId, rules, pool, onSaved }) {
  const [rows, setRows] = useState([]);
  const [msg, setMsg] = useState({ error: "", success: "" });

  // Reset only when the saved distribution really changes, not on every poll/refetch.
  const saved = JSON.stringify(rules.map((r) => Number(r.percentage)));
  useEffect(() => {
    const list = JSON.parse(saved);
    setRows(list.length ? list.map(String) : ["50", "30", "20"]);
  }, [saved]);

  const total = rows.reduce((s, v) => s + (Number(v) || 0), 0);
  const ok = Math.abs(total - 100) < 0.005;

  const save = async () => {
    setMsg({ error: "", success: "" });
    try {
      const res = await prizesApi.setRules(tournamentId, rows.map((p, i) => ({ placement: i + 1, percentage: p })));
      setMsg({ error: "", success: res.message });
      onSaved();
    } catch (e) {
      const p = extractApiErrors(e);
      setMsg({ error: Object.values(p.fields || {}).flat().join(" ") || p.general, success: "" });
    }
  };

  return (
    <div className="form-stack" data-testid="prize-editor">
      <h4 style={{ margin: 0 }}>Edit distribution <HelpTooltip text="Percentages must add up to exactly 100%. Any leftover cents from rounding go to 1st place. Locked once the tournament finishes." /></h4>
      {msg.error && <div className="alert alert-error">{msg.error}</div>}
      {msg.success && <div className="alert alert-success">{msg.success}</div>}
      {rows.map((v, i) => (
        <div key={i} className="row-gap">
          <span style={{ width: 70 }}>Place {i + 1}</span>
          <input className="input" type="number" min="0" max="100" step="0.01" style={{ maxWidth: 110 }} value={v}
            onChange={(e) => setRows(rows.map((x, j) => (j === i ? e.target.value : x)))} aria-label={`Percentage for place ${i + 1}`} />
          <span className="muted">% = {fmtMoney((Number(pool) * (Number(v) || 0)) / 100)}</span>
        </div>
      ))}
      <div className="row-gap">
        <button className="btn btn-secondary btn-sm" disabled={rows.length >= 8} onClick={() => setRows([...rows, "0"])}>Add place</button>
        <button className="btn btn-secondary btn-sm" disabled={rows.length <= 1} onClick={() => setRows(rows.slice(0, -1))}>Remove last</button>
        <b className={ok ? "total-ok" : "total-bad"} data-testid="prize-total">Total: {total.toFixed(2)}%</b>
        <button className="btn btn-primary btn-sm" disabled={!ok} onClick={save}>Save distribution</button>
      </div>
    </div>
  );
}
