import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Plus, Trash2, Upload } from "lucide-react";
import { extractApiErrors } from "../../api/authApi";
import { archiveApi } from "../../api/coreApi";

const STATS = [["matches", "Games"], ["wwcd", "WWCD"], ["placement_points", "Place pts"], ["kill_points", "Kill pts"], ["total_points", "Total"]];

/** Upload poster pictures, check what was read once, save. */
export default function PastEventPosterPage() {
  const navigate = useNavigate();
  const [files, setFiles] = useState([]);
  const [draft, setDraft] = useState(null);
  const [engine, setEngine] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const pick = (e) => { setFiles(Array.from(e.target.files || []).slice(0, 6)); setError(""); };
  const read = async () => {
    setBusy(true); setError("");
    try {
      const d = await archiveApi.readPosters(files);
      setEngine(d.engine); setDraft({ event: d.event, placings: d.placings, awards: d.awards, notes: d.notes });
    } catch (er) {
      const x = extractApiErrors(er);
      setError(er.response?.data?.detail || x.fields?.images || x.general || "Could not read the pictures.");
    } finally { setBusy(false); }
  };
  const save = async () => {
    setBusy(true); setError("");
    try {
      const clean = (r) => Object.fromEntries(Object.entries(r).filter(([, v]) => v !== null && v !== ""));
      const body = { event: clean({ ...draft.event, prize_pool: draft.event.prize_pool || null }), placings: draft.placings.map(clean), awards: draft.awards.map(clean) };
      const saved = await archiveApi.saveDraft(body, files[0]);
      navigate(`/past-events/${saved.id}`);
    } catch (er) {
      const x = extractApiErrors(er);
      setError(Object.values(x.fields || {}).flat().join(" ") || x.general || "Could not save.");
    } finally { setBusy(false); }
  };

  const setEv = (k) => (e) => setDraft({ ...draft, event: { ...draft.event, [k]: e.target.value } });
  const setPl = (i, k, v) => setDraft({ ...draft, placings: draft.placings.map((p, j) => (j === i ? { ...p, [k]: v } : p)) });
  const setAw = (i, k, v) => setDraft({ ...draft, awards: draft.awards.map((a, j) => (j === i ? { ...a, [k]: v } : a)) });
  const num = (v) => (v === "" ? null : Number(v));

  return (
    <div className="form-stack" style={{ gap: 16 }}>
      <div>
        <h1 className="page-title">Add a past event from posters</h1>
        <p className="muted" style={{ marginBottom: 0 }}>
          Upload the ranking, prize pool and champion pictures together (up to 6). The site reads them into a table. Check it once, fix anything wrong, then save.
          Do not upload pictures with phone numbers or personal details.
        </p>
      </div>
      {error && <div className="alert alert-error" role="alert">{error}</div>}

      {!draft && (
        <div className="card form-stack">
          <label className="form-label" htmlFor="poster-files">Poster pictures (JPG, PNG or WebP, max 5 MB each)</label>
          <input id="poster-files" type="file" className="input" accept="image/jpeg,image/png,image/webp" multiple onChange={pick} />
          {files.length > 0 && <p className="muted small" style={{ margin: 0 }}>{files.length} picture{files.length > 1 ? "s" : ""} selected</p>}
          <div className="row-gap">
            <button className="btn btn-primary" onClick={read} disabled={!files.length || busy}><Upload size={16} /> {busy ? "Reading… this takes up to a minute" : "Read posters"}</button>
            <Link className="btn btn-ghost" to="/past-events/new">Type it in instead</Link>
          </div>
        </div>
      )}

      {draft && (
        <>
          <div className="alert alert-info">Read by {engine === "claude" ? "Claude" : "Gemini"}. Check the numbers against your picture before saving.</div>
          {draft.notes.length > 0 && <div className="alert alert-warn"><b>Check these:</b><ul style={{ margin: "6px 0 0", paddingLeft: 18 }}>{draft.notes.map((n, i) => <li key={i}>{n}</li>)}</ul></div>}
          <div className="card form-stack">
            <h2 style={{ margin: 0 }}>Event</h2>
            <div className="grid-2">
              <div className="form-group"><label className="form-label">Event name</label><input className="input" value={draft.event.name || ""} onChange={setEv("name")} /></div>
              <div className="form-group"><label className="form-label">Game</label><input className="input" value={draft.event.game || ""} onChange={setEv("game")} /></div>
              <div className="form-group"><label className="form-label">Type</label>
                <select className="select" value={draft.event.event_type} onChange={setEv("event_type")}><option value="TOURNAMENT">Tournament</option><option value="SCRIM">Scrim (practice)</option></select></div>
              <div className="form-group"><label className="form-label">Date</label><input type="date" className="input" value={draft.event.event_date || ""} onChange={setEv("event_date")} /></div>
              <div className="form-group"><label className="form-label">Organizer</label><input className="input" value={draft.event.organizer_name || ""} onChange={setEv("organizer_name")} /></div>
              <div className="form-group"><label className="form-label">Prize pool (Rs.)</label><input type="number" min="0" className="input" value={draft.event.prize_pool ?? ""} onChange={setEv("prize_pool")} /></div>
            </div>
          </div>

          <div className="card">
            <h2 style={{ marginTop: 0 }}>Results ({draft.placings.length} teams)</h2>
            <div className="table-wrap"><table className="table">
              <thead><tr><th>Place</th><th>Team</th>{STATS.map(([, l]) => <th key={l}>{l}</th>)}<th /></tr></thead>
              <tbody>{draft.placings.map((p, i) => (
                <tr key={i}>
                  <td><input className="input" type="number" min="1" style={{ width: 64 }} aria-label={`Place row ${i + 1}`} value={p.rank} onChange={(e) => setPl(i, "rank", num(e.target.value))} /></td>
                  <td><input className="input" aria-label={`Team row ${i + 1}`} value={p.team_name} onChange={(e) => setPl(i, "team_name", e.target.value)} /></td>
                  {STATS.map(([k, l]) => <td key={k}><input className="input" type="number" min="0" style={{ width: 78 }} aria-label={`${l} row ${i + 1}`} value={p[k] ?? ""} onChange={(e) => setPl(i, k, num(e.target.value))} /></td>)}
                  <td><button className="btn btn-ghost btn-sm" aria-label={`Remove row ${i + 1}`} onClick={() => setDraft({ ...draft, placings: draft.placings.filter((_, j) => j !== i) })}><Trash2 size={14} /></button></td>
                </tr>))}</tbody>
            </table></div>
            <button className="btn btn-ghost btn-sm" style={{ marginTop: 8 }} onClick={() => setDraft({ ...draft, placings: [...draft.placings, { rank: (draft.placings.at(-1)?.rank || 0) + 1, team_name: "" }] })}><Plus size={14} /> Add team</button>
          </div>

          <div className="card">
            <h2 style={{ marginTop: 0 }}>Awards</h2>
            {draft.awards.length === 0 && <p className="muted">No awards were found. You can add them on the event page later.</p>}
            {draft.awards.map((a, i) => (
              <div className="row-gap" key={i} style={{ marginBottom: 8 }}>
                <input className="input" style={{ width: 130 }} aria-label={`Award ${i + 1}`} value={a.title} onChange={(e) => setAw(i, "title", e.target.value)} />
                <input className="input" aria-label={`Player ${i + 1}`} value={a.player_name} onChange={(e) => setAw(i, "player_name", e.target.value)} />
                <input className="input" aria-label={`Award team ${i + 1}`} value={a.team_name || ""} onChange={(e) => setAw(i, "team_name", e.target.value)} />
                <button className="btn btn-ghost btn-sm" aria-label={`Remove award ${i + 1}`} onClick={() => setDraft({ ...draft, awards: draft.awards.filter((_, j) => j !== i) })}><Trash2 size={14} /></button>
              </div>))}
          </div>

          <div className="row-gap">
            <button className="btn btn-primary" onClick={save} disabled={busy || !draft.event.name || !draft.event.game || !draft.placings.length}>{busy ? "Saving…" : "Save event"}</button>
            <button className="btn btn-ghost" onClick={() => setDraft(null)} disabled={busy}>Start over</button>
          </div>
        </>
      )}
    </div>
  );
}
