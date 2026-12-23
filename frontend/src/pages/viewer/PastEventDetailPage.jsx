import React, { useCallback, useEffect, useState } from "react";
import BackLink from "../../components/BackLink";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Pencil, Trash2, Trophy } from "lucide-react";
import { extractApiErrors } from "../../api/authApi";
import { archiveApi, money } from "../../api/coreApi";
import { useAuth } from "../../context/AuthContext";
import { GameName } from "../../components/GameArt";

const AWARD_PRESETS = ["MVP", "Top fragger", "Best IGL", "Best rookie"];

function AddRow({ label, fields, onSubmit, resetKey }) {
  const blank = Object.fromEntries(fields.map((x) => [x.k, x.init ?? ""]));
  const [v, setV] = useState(blank);
  const [img, setImg] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [key, setKey] = useState(0);
  // when the list changes (resetKey), start the next row fresh, e.g. with the next free place number
  useEffect(() => { setV(Object.fromEntries(fields.map((x) => [x.k, x.init ?? ""]))); }, [resetKey]); // eslint-disable-line react-hooks/exhaustive-deps
  const go = async (e) => {
    e.preventDefault(); setErr(""); setBusy(true);
    try { await onSubmit({ ...v, ...(img && { image: img }) }); setV(blank); setImg(null); setKey(key + 1); }
    catch (er) { const x = extractApiErrors(er); setErr(Object.values(x.fields || {}).join(" ") || x.general); }
    finally { setBusy(false); }
  };
  return (
    <form className="add-row" onSubmit={go} aria-label={label}>
      {fields.map((x) => (
        <label key={x.k} className="add-field"><span className="small muted">{x.p}{x.req ? "" : " (optional)"}</span>
          <input className="input" type={x.t || "text"} min={x.t === "number" ? 0 : undefined}
            list={x.list} value={v[x.k]} onChange={(e) => setV({ ...v, [x.k]: e.target.value })} required={x.req} /></label>
      ))}
      <label className="add-field"><span className="small muted">Picture (optional)</span><input key={key} type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => setImg(e.target.files[0] || null)} /></label>
      <button className="btn btn-primary btn-sm" disabled={busy}>{busy ? "Adding…" : label}</button>
      {err && <span className="field-error" style={{ flexBasis: "100%" }}>{err}</span>}
    </form>
  );
}

/** One past event: podium, full placings, awards. Owner or admin can edit. */
export default function PastEventDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [e, setE] = useState(null);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(null);
  const load = useCallback(() => archiveApi.get(id).then(setE).catch(() => setError("This event was not found.")), [id]);
  useEffect(() => { load(); }, [load]);

  if (error) return <div className="alert alert-error">{error} <Link to="/past-events">Back to past events</Link></div>;
  if (!e) return <div className="skeleton t-skel" style={{ height: 240 }} />;
  const canEdit = user && (user.role === "ADMIN" || user.role === "ORGANIZER");  // any organizer can correct a past event
  const canDelete = user && (user.role === "ADMIN" || e.created_by === user.id);
  const showStats = e.placings.some((p) => p.total_points != null || p.wwcd != null) || (canEdit && e.game && /pubg|free fire/i.test(e.game));
  const stat = (v) => (v == null ? <span className="muted">-</span> : v);
  const isScrim = e.event_type === "SCRIM";
  const showPrize = !isScrim && (e.placings.some((p) => p.prize_amount) || canEdit);
  const nextRank = (e.placings.at(-1)?.rank || 0) + 1;
  const del = (fn, text) => async () => { if (window.confirm(text)) { await fn(); load(); } };

  return (
    <div className="form-stack" style={{ gap: 18 }}>
      <BackLink to="/past-events">Past events</BackLink>
      <section className="event-hero">
        {e.image && <img src={e.image} alt={`${e.name} cover`} />}
        <div className="event-hero-text">
          <h1 className="page-title" style={{ margin: 0 }}>{e.name}</h1>
          {e.event_type === "SCRIM" && <span className="badge badge-scrim" style={{ alignSelf: "flex-start" }}>Scrim (practice)</span>}
          <p className="muted" style={{ margin: "6px 0 0" }}>
            <GameName game={e.game} />{e.event_date ? ` · ${new Date(e.event_date).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })}` : ""}
            {e.organizer_name ? ` · by ${e.organizer_name}` : ""}</p>
          {!isScrim && e.prize_pool && <b className="pixel">{money(e.prize_pool)} prize pool</b>}
          {e.summary && <p style={{ maxWidth: "60ch" }}>{e.summary}</p>}
          {canEdit && <div className="row-gap">
            <Link className="btn btn-ghost btn-sm" to={`/past-events/${e.id}/edit`}><Pencil size={14} /> Edit event</Link>
            {canDelete && <button className="btn btn-ghost btn-sm" onClick={async () => { if (window.confirm("Delete this event and all its results?")) { await archiveApi.remove(e.id); navigate("/past-events"); } }}><Trash2 size={14} /> Delete event</button>}
          </div>}
        </div>
      </section>

      <section aria-label="Final placings">
        <h2>Final placings</h2>
        {e.placings.length === 0 ? <p className="muted">No placings added yet.</p> : (
          <div className="table-wrap"><table className="table">
            <thead><tr><th>Place</th><th>Team</th>{showStats && <><th title="Games played">Games</th><th title="Chicken dinners (1st place in a game)">WWCD</th><th>Place pts</th><th>Kill pts</th><th>Total</th></>}{showPrize && <th>Prize</th>}<th /></tr></thead>
            <tbody>{e.placings.map((p) => editing === p.id ? (
              <EditRow key={p.id} p={p} showStats={showStats || canEdit} showPrize={showPrize} onCancel={() => setEditing(null)}
                onSave={async (v) => { await archiveApi.updatePlacing(p.id, v); setEditing(null); load(); }} />
            ) : (
              <tr key={p.id}>
                <td><b className="pixel">#{p.rank}</b></td>
                <td><span className="row-gap" style={{ gap: 10 }}>{p.image && <img className="thumb" src={p.image} alt="" loading="lazy" />}{p.team_name}</span></td>
                {showStats && <><td>{stat(p.matches)}</td><td>{stat(p.wwcd)}</td><td>{stat(p.placement_points)}</td><td>{stat(p.kill_points)}</td><td><b>{stat(p.total_points)}</b></td></>}
                {showPrize && <td>{money(p.prize_amount) || <span className="muted">Not announced</span>}</td>}
                <td>{canEdit && <span className="row-gap" style={{ gap: 4 }}><button className="btn btn-ghost btn-sm" aria-label={`Edit place ${p.rank}`} onClick={() => setEditing(p.id)}><Pencil size={14} /></button><button className="btn btn-ghost btn-sm" aria-label={`Remove place ${p.rank}`} onClick={del(() => archiveApi.removePlacing(p.id), `Remove place ${p.rank}?`)}><Trash2 size={14} /></button></span>}</td>
              </tr>))}</tbody>
          </table></div>
        )}
        {canEdit && <AddRow label="Add placing" resetKey={nextRank} onSubmit={(v) => archiveApi.addPlacing({ ...v, event: e.id }).then(load)}
          fields={[{ k: "rank", p: "Place (1, 2, 3…)", t: "number", req: true, init: nextRank }, { k: "team_name", p: "Team name", req: true }, { k: "wwcd", p: "WWCD", t: "number" }, { k: "placement_points", p: "Place pts", t: "number" }, { k: "kill_points", p: "Kill pts", t: "number" }, { k: "total_points", p: "Total pts", t: "number" }, ...(isScrim ? [] : [{ k: "prize_amount", p: "Prize (Rs.)", t: "number" }])]} />}
      </section>

      <section aria-label="Awards">
        <h2>Awards</h2>
        {e.awards.length === 0 ? <p className="muted">No awards added yet.</p> : (
          <div className="event-grid">{e.awards.map((a) => (
            <div key={a.id} className="card award-card">
              {a.image ? <img src={a.image} alt={`${a.title}: ${a.player_name}`} loading="lazy" /> : <Trophy size={26} />}
              <span className="muted small">{a.title}</span><b>{a.player_name}</b>
              {a.team_name && <span className="small">{a.team_name}</span>}
              {a.prize_amount && <span className="pixel small">{money(a.prize_amount)}</span>}
              {canEdit && <button className="btn btn-ghost btn-sm" aria-label={`Remove ${a.title}`} onClick={del(() => archiveApi.removeAward(a.id), `Remove ${a.title}?`)}><Trash2 size={14} /></button>}
            </div>))}</div>
        )}
        {canEdit && <>
          <datalist id="award-presets">{AWARD_PRESETS.map((x) => <option key={x} value={x} />)}</datalist>
          <AddRow label="Add award" resetKey={e.awards.length} onSubmit={(v) => archiveApi.addAward({ ...v, event: e.id }).then(load)}
            fields={[{ k: "title", p: "Award (e.g. MVP)", req: true, list: "award-presets" }, { k: "player_name", p: "Player name", req: true }, { k: "team_name", p: "Team" }, { k: "prize_amount", p: "Prize (Rs.)", t: "number" }]} />
        </>}
      </section>
    </div>
  );
}

const EDIT_COLS = ["matches", "wwcd", "placement_points", "kill_points", "total_points"];

/** One placing turned into inputs, so an organizer can correct a name, the points or the prize in place. */
function EditRow({ p, showStats, showPrize, onSave, onCancel }) {
  const [v, setV] = useState({ team_name: p.team_name, ...Object.fromEntries(EDIT_COLS.map((k) => [k, p[k] ?? ""])), prize_amount: p.prize_amount ?? "" });
  const [err, setErr] = useState("");
  const set = (k) => (ev) => setV({ ...v, [k]: ev.target.value });
  const save = async () => {
    try {
      await onSave({ team_name: v.team_name, ...Object.fromEntries(EDIT_COLS.map((k) => [k, v[k] === "" ? null : Number(v[k])])), ...(showPrize && { prize_amount: v.prize_amount === "" ? null : Number(v.prize_amount) }) });
    } catch (er) { setErr(Object.values(er.response?.data || {}).flat().join(" ") || "Could not save."); }
  };
  return (
    <tr>
      <td><b className="pixel">#{p.rank}</b></td>
      <td><input className="input" aria-label="Team name" value={v.team_name} onChange={set("team_name")} />{err && <span className="field-error">{err}</span>}</td>
      {showStats && EDIT_COLS.map((k) => <td key={k}><input className="input" type="number" min="0" style={{ width: 78 }} aria-label={k.replace("_", " ")} value={v[k]} onChange={set(k)} /></td>)}
      {showPrize && <td><input className="input" type="number" min="0" style={{ width: 96 }} aria-label="Prize" value={v.prize_amount} onChange={set("prize_amount")} /></td>}
      <td><span className="row-gap" style={{ gap: 4 }}><button className="btn btn-primary btn-sm" onClick={save}>Save</button><button className="btn btn-ghost btn-sm" onClick={onCancel}>Cancel</button></span></td>
    </tr>
  );
}
