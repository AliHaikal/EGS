import React, { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { extractApiErrors } from "../../api/authApi";
import { GAMES, archiveApi } from "../../api/coreApi";

const EMPTY = { name: "", game: GAMES[0], event_type: "TOURNAMENT", organizer_name: "", event_date: "", prize_pool: "", summary: "" };

/** Add or edit a past event. Placings and awards are added on the event page afterwards. */
export default function PastEventFormPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [f, setF] = useState(EMPTY);
  const [image, setImage] = useState(null);
  const [errors, setErrors] = useState({});
  const [general, setGeneral] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!id) return;
    archiveApi.get(id).then((e) => setF({
      name: e.name, game: e.game, event_type: e.event_type || "TOURNAMENT", organizer_name: e.organizer_name || "", event_date: e.event_date || "",
      prize_pool: e.prize_pool ? Number(e.prize_pool) : "", summary: e.summary || "",
    })).catch((er) => setGeneral(extractApiErrors(er).general));
  }, [id]);

  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const submit = async (e) => {
    e.preventDefault(); setErrors({}); setGeneral(""); setBusy(true);
    try {
      const body = { ...f, ...(image && { image }) };
      const saved = id ? await archiveApi.update(id, body) : await archiveApi.create(body);
      navigate(`/past-events/${saved.id}`);
    } catch (er) {
      const x = extractApiErrors(er); setErrors(x.fields || {}); setGeneral(x.general || "");
    } finally { setBusy(false); }
  };
  const err = (k) => errors[k] && <span className="field-error">{errors[k]}</span>;

  return (
    <form className="card form-stack" style={{ maxWidth: 640, margin: "0 auto" }} onSubmit={submit} noValidate>
      <h1 className="page-title" style={{ fontSize: "1.9rem" }}>{id ? "Edit past event" : "Add a past event"}</h1>
      <p className="muted" style={{ margin: 0 }}>Enter the event first. You add the placings and awards on the next page.</p>
      {general && <div className="alert alert-error">{general}</div>}
      <div className="form-group"><label className="form-label" htmlFor="pe-name">Event name</label>
        <input id="pe-name" className="input" value={f.name} onChange={set("name")} required />{err("name")}</div>
      <div className="grid-2">
        <div className="form-group"><label className="form-label" htmlFor="pe-game">Game</label>
          <input id="pe-game" className="input" list="pe-games" value={f.game} onChange={set("game")} required />
          <datalist id="pe-games">{GAMES.map((g) => <option key={g} value={g} />)}</datalist>{err("game")}</div>
        <div className="form-group"><label className="form-label" htmlFor="pe-type">Type</label>
          <select id="pe-type" className="select" value={f.event_type} onChange={set("event_type")}>
            <option value="TOURNAMENT">Tournament</option><option value="SCRIM">Scrim (practice)</option></select>{err("event_type")}</div>
        <div className="form-group"><label className="form-label" htmlFor="pe-date">Date</label>
          <input id="pe-date" type="date" className="input" value={f.event_date} onChange={set("event_date")} />{err("event_date")}</div>
        <div className="form-group"><label className="form-label" htmlFor="pe-org">Organizer</label>
          <input id="pe-org" className="input" value={f.organizer_name} onChange={set("organizer_name")} />{err("organizer_name")}</div>
        <div className="form-group"><label className="form-label" htmlFor="pe-prize">Total prize pool (Rs.)</label>
          <input id="pe-prize" type="number" min="0" className="input" value={f.prize_pool} onChange={set("prize_pool")} />{err("prize_pool")}</div>
      </div>
      <div className="form-group"><label className="form-label" htmlFor="pe-sum">Short summary (optional)</label>
        <textarea id="pe-sum" className="input" rows={3} maxLength={600} value={f.summary} onChange={set("summary")} />{err("summary")}</div>
      <div className="form-group"><label className="form-label" htmlFor="pe-img">Cover picture (JPG, PNG or WebP, up to 5 MB)</label>
        <input id="pe-img" type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => setImage(e.target.files[0] || null)} />{err("image")}</div>
      <div className="row-gap">
        <button className="btn btn-primary" disabled={busy}>{busy ? "Saving…" : id ? "Save changes" : "Save and continue"}</button>
        <Link className="btn btn-ghost" to={id ? `/past-events/${id}` : "/past-events"}>Cancel</Link>
      </div>
    </form>
  );
}
