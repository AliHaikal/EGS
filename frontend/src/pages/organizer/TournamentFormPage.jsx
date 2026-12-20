import React, { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { extractApiErrors } from "../../api/authApi";
import { BRACKET_FORMATS, DEFAULT_PLACEMENT_POINTS, GAMES, isBattleRoyale, tournamentsApi } from "../../api/coreApi";
import HelpTooltip from "../../components/HelpTooltip";
import PointsEditor from "../../components/PointsEditor";
import { isSoon } from "../../components/GameArt";

// <input type="datetime-local"> wants "YYYY-MM-DDTHH:mm" in local time.
const toLocal = (iso) => {
  if (!iso) return "";
  const d = new Date(iso);
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
};
const toIso = (local) => (local ? new Date(local).toISOString() : null);

const EMPTY = {
  name: "", game: GAMES[0], format: "BATTLE_ROYALE", event_type: "TOURNAMENT", placement_points: DEFAULT_PLACEMENT_POINTS, kill_points: 1, participant_type: "TEAM", seeding_mode: "RANDOM",
  max_participants: 8, max_team_size: 5, checkin_required: false, prize_pool: 0, start_date: "", end_date: "", registration_deadline: "", description: "",
};

/** Create (SRS-36..40) or edit (SRS-43..45) a tournament. */
export default function TournamentFormPage() {
  const { id } = useParams();
  const editing = Boolean(id);
  const navigate = useNavigate();
  const [f, setF] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [general, setGeneral] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!editing) return;
    tournamentsApi.get(id).then((t) => setF({
      ...t, start_date: toLocal(t.start_date), end_date: toLocal(t.end_date),
      registration_deadline: toLocal(t.registration_deadline), prize_pool: Number(t.prize_pool),
    })).catch((e) => setGeneral(extractApiErrors(e).general));
  }, [editing, id]);

  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const br = isBattleRoyale(f.game);
  const scrim = f.event_type === "SCRIM";
  // The game decides the format: battle royale games use a points table, the rest use a bracket.
  const setGame = (e) => {
    const game = e.target.value;
    setF({ ...f, game, format: isBattleRoyale(game) ? "BATTLE_ROYALE" : (f.format === "BATTLE_ROYALE" ? "SINGLE_ELIMINATION" : f.format) });
  };

  const submit = async (e) => {
    e.preventDefault();
    setErrors({}); setGeneral(""); setBusy(true);
    const body = {
      name: f.name, game: f.game, format: f.format, participant_type: f.participant_type,
      seeding_mode: f.seeding_mode, max_participants: Number(f.max_participants),
      max_team_size: Number(f.max_team_size), prize_pool: String(f.prize_pool || 0),
      start_date: toIso(f.start_date), end_date: toIso(f.end_date),
      registration_deadline: toIso(f.registration_deadline), description: f.description,
      event_type: f.event_type, checkin_required: !!f.checkin_required,
      ...(scrim && { prize_pool: 0 }),
    };
    if (br) {
      body.format = "BATTLE_ROYALE";
      body.kill_points = Number(f.kill_points || 0);
      body.placement_points = Object.fromEntries(Object.entries(f.placement_points).filter(([, v]) => v !== "").map(([k, v]) => [k, Number(v)]));
    }
    if (!body.registration_deadline) delete body.registration_deadline;
    try {
      const res = editing ? await tournamentsApi.update(id, body) : await tournamentsApi.create(body);
      navigate(`/tournaments/${res.tournament.id}`, { replace: true });
    } catch (err) {
      const p = extractApiErrors(err);
      setErrors(p.fields); setGeneral(p.general);
    } finally { setBusy(false); }
  };

  const Err = ({ k }) => (errors[k] ? <span className="field-error">{errors[k]}</span> : null);

  return (
    <form className="card form-stack" style={{ maxWidth: 720, margin: "0 auto" }} onSubmit={submit}>
      <Link to={editing ? `/tournaments/${id}` : "/tournaments"} className="muted">← Back</Link>
      <h1 className="page-title">{editing ? "Edit tournament" : "Create tournament"}</h1>
      {general && <div className="alert alert-error">{general}</div>}

      <div className="form-group">
        <label className="form-label">Name <HelpTooltip text="Must be unique across the platform." /></label>
        <input className="input" required value={f.name} onChange={set("name")} /><Err k="name" />
      </div>
      <div className="two-col">
        <div className="form-group"><label className="form-label">Type <HelpTooltip text="A scrim is a practice session: one day, no prizes, and it never counts toward global rankings." /></label>
          <select className="select" value={f.event_type} onChange={set("event_type")} disabled={editing}>
            <option value="TOURNAMENT">Tournament</option><option value="SCRIM">Scrim (practice)</option></select><Err k="event_type" /></div>
        <div className="form-group"><label className="form-label">Game</label>
          <select className="select" value={f.game} onChange={setGame}>{GAMES.map((g) => <option key={g} value={g} disabled={isSoon(g) && g !== f.game}>{isSoon(g) ? `${g} (coming soon)` : g}</option>)}</select><Err k="game" /></div>
      </div>
      {br ? (
        <>
          <p className="muted small" style={{ margin: 0 }}>{f.game} is a battle royale game, so teams are ranked on a points table over several games instead of a bracket.{scrim ? " Scrims run on a single day." : " Games can be played over several days."}</p>
          <Err k="format" />
          <PointsEditor table={f.placement_points} kill={f.kill_points} onChange={({ table, kill }) => setF({ ...f, placement_points: table, kill_points: kill })} />
          <Err k="placement_points" /><Err k="kill_points" />
        </>
      ) : (
        <div className="form-group"><label className="form-label">Format</label>
          <select className="select" value={f.format} onChange={set("format")}>{BRACKET_FORMATS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select><Err k="format" /></div>
      )}
      <div className="two-col">
        <div className="form-group"><label className="form-label">Entries are</label>
          <select className="select" value={f.participant_type} onChange={set("participant_type")}>
            <option value="TEAM">Teams</option><option value="SOLO">Solo players</option></select></div>
        <div className="form-group"><label className="form-label">Seeding <HelpTooltip text="Random shuffles entries; Ranked uses global player ranking." /></label>
          <select className="select" value={f.seeding_mode} onChange={set("seeding_mode")}>
            <option value="RANDOM">Random</option><option value="RANKED">Ranked</option></select></div>
      </div>
      <div className="two-col">
        <div className="form-group"><label className="form-label">Max participants (2–256)</label>
          <input className="input" type="number" min="2" max="256" value={f.max_participants} onChange={set("max_participants")} /><Err k="max_participants" /></div>
        <div className="form-group"><label className="form-label">Max players per team (1–10) <HelpTooltip text="Teams larger than this cannot register." /></label>
          <input className="input" type="number" min="1" max="10" value={f.max_team_size} onChange={set("max_team_size")} /><Err k="max_team_size" /></div>
      </div>
      <label className="row-gap" style={{ alignItems: "center" }}>
        <input type="checkbox" checked={!!f.checkin_required} onChange={(e) => setF({ ...f, checkin_required: e.target.checked })} />
        <span>Require check-in <HelpTooltip text="Registered entries must confirm before the event. When you close check-in, no-shows lose their slot to the waitlist." /></span>
      </label>
      {scrim
        ? <p className="muted small" style={{ margin: 0 }}>Scrims are practice matches, so they have no prize pool.</p>
        : <div className="form-group"><label className="form-label">Total prize pool (Rs.)</label>
          <input className="input" type="number" min="0" value={f.prize_pool} onChange={set("prize_pool")} /><Err k="prize_pool" /></div>}
      <div className="two-col">
        <div className="form-group"><label className="form-label">Starts</label>
          <input className="input" type="datetime-local" required value={f.start_date} onChange={set("start_date")} /><Err k="start_date" /></div>
        <div className="form-group"><label className="form-label">Ends (optional)</label>
          <input className="input" type="datetime-local" value={f.end_date} onChange={set("end_date")} /><Err k="end_date" /></div>
      </div>
      <div className="form-group"><label className="form-label">Registration closes <HelpTooltip text="Leave empty to close registration when the tournament starts." /></label>
        <input className="input" type="datetime-local" value={f.registration_deadline} onChange={set("registration_deadline")} /><Err k="registration_deadline" /></div>
      <div className="form-group"><label className="form-label">Description</label>
        <textarea className="input" rows={4} value={f.description} onChange={set("description")} /></div>

      <button className="btn btn-primary" disabled={busy}>{busy ? "Saving…" : editing ? "Save changes" : "Create tournament"}</button>
    </form>
  );
}
