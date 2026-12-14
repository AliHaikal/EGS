import React, { useEffect, useState } from "react";
import { extractApiErrors } from "../api/authApi";
import { matchesApi } from "../api/coreApi";
import HelpTooltip from "./HelpTooltip";

const toLocalInput = (iso) => {
  if (!iso) return "";
  const d = new Date(iso);
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 16);
};

/** Schedule / start / submit result for the selected match (SRS-78, SRS-80..84, UC-16, UC-17). */
export default function OrganizerMatchPanel({ match, onDone, onClose }) {
  const [when, setWhen] = useState("");
  const [dur, setDur] = useState(60);
  const [winner, setWinner] = useState("");
  const [sa, setSa] = useState("");
  const [sb, setSb] = useState("");
  const [msg, setMsg] = useState({ error: "", success: "" });

  useEffect(() => {
    setWhen(toLocalInput(match.scheduled_at));
    setDur(match.duration_minutes || 60);
    setWinner(""); setSa(""); setSb(""); setMsg({ error: "", success: "" });
  }, [match.id, match.scheduled_at, match.duration_minutes]);

  const run = async (fn) => {
    setMsg({ error: "", success: "" });
    try {
      const res = await fn();
      setMsg({ error: "", success: res.message });
      onDone();
    } catch (e) {
      const p = extractApiErrors(e);
      setMsg({ error: Object.values(p.fields || {}).flat().join(" ") || p.general, success: "" });
    }
  };

  const a = match.participant_a, b = match.participant_b;
  const ready = a && b && !match.is_bye;
  const done = match.status === "COMPLETED" || match.status === "CANCELLED";
  const num = (v) => (v === "" ? null : Number(v));

  return (
    <div className="card form-stack" data-testid="match-panel">
      <div className="row-gap" style={{ justifyContent: "space-between" }}>
        <h3 style={{ margin: 0 }}>Match #{match.match_number}: {a?.name || "TBD"} vs {b?.name || "TBD"}</h3>
        <button className="btn btn-secondary btn-sm" onClick={onClose}>Close</button>
      </div>
      {msg.error && <div className="alert alert-error">{msg.error}</div>}
      {msg.success && <div className="alert alert-success">{msg.success}</div>}
      {!ready && !done && <p className="muted" style={{ margin: 0 }}>Waiting for both participants to be decided.</p>}
      {ready && !done && (
        <>
          <div className="row-gap">
            <input className="input" type="datetime-local" style={{ maxWidth: 230 }} value={when}
              onChange={(e) => setWhen(e.target.value)} aria-label="Match start" />
            <input className="input" type="number" min="5" max="720" style={{ maxWidth: 110 }} value={dur}
              onChange={(e) => setDur(e.target.value)} aria-label="Duration (minutes)" />
            <button className="btn btn-secondary" disabled={!when}
              onClick={() => run(() => matchesApi.schedule(match.id, new Date(when).toISOString(), Number(dur)))}>Schedule</button>
            {match.status === "UPCOMING" && (
              <button className="btn btn-secondary" onClick={() => run(() => matchesApi.start(match.id))}>Start match</button>
            )}
          </div>
          <div className="form-group">
            <label className="form-label">Result <HelpTooltip text="Choose the winner. Scores are optional but must be given for both sides and cannot be a draw. A result cannot be changed afterwards." /></label>
            <div className="row-gap">
              <select className="select" style={{ maxWidth: 220 }} value={winner} onChange={(e) => setWinner(e.target.value)} aria-label="Winner">
                <option value="">Select winner…</option>
                <option value={a.id}>{a.name}</option>
                <option value={b.id}>{b.name}</option>
              </select>
              <input className="input" type="number" min="0" placeholder={`${a.name} score`} style={{ maxWidth: 130 }} value={sa} onChange={(e) => setSa(e.target.value)} aria-label="Score A" />
              <input className="input" type="number" min="0" placeholder={`${b.name} score`} style={{ maxWidth: 130 }} value={sb} onChange={(e) => setSb(e.target.value)} aria-label="Score B" />
              <button className="btn btn-primary" disabled={!winner}
                onClick={() => run(() => matchesApi.submitResult(match.id, { winner: Number(winner), score_a: num(sa), score_b: num(sb) }))}>
                Submit result
              </button>
            </div>
            <span className="muted small">Scores are optional. Results cannot be changed once submitted.</span>
          </div>
        </>
      )}
      {done && <p className="muted" style={{ margin: 0 }}>This match is {match.status.toLowerCase()}; its result is final.</p>}
    </div>
  );
}
