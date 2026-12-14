import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { extractApiErrors } from "../api/authApi";
import { GAMES, playersApi } from "../api/coreApi";
import HelpTooltip from "./HelpTooltip";
import Pagination from "./Pagination";

const BLANK = { full_name: "", username: "", email: "", password: "", in_game_name: "", contact_number: "", preferred_games: [] };

/** Player list with filters + register form for Admin and Organizer (SRS-52..55, SRS-60, SRS-61). */
export default function PlayersManager() {
  const [rows, setRows] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [f, setF] = useState({ search: "", game: "", status: "" });
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState(BLANK);
  const [errors, setErrors] = useState({});
  const [banner, setBanner] = useState({ error: "", success: "" });
  const [showForm, setShowForm] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = { page, ordering: "global_rank" };
      Object.entries(f).forEach(([k, v]) => { if (v.trim()) params[k] = v.trim(); });
      const d = await playersApi.list(params);
      setRows(d.results || []); setCount(d.count || 0);
    } catch (e) { setBanner({ error: extractApiErrors(e).general, success: "" }); } finally { setLoading(false); }
  }, [page, f]);
  useEffect(() => { load(); }, [load]);

  const setFilter = (k) => (e) => { setPage(1); setF({ ...f, [k]: e.target.value }); };
  const toggleGame = (g) => setForm({ ...form, preferred_games: form.preferred_games.includes(g) ? form.preferred_games.filter((x) => x !== g) : [...form.preferred_games, g] });
  const submit = async (e) => {
    e.preventDefault(); setErrors({}); setBanner({ error: "", success: "" });
    try {
      const res = await playersApi.register(form);
      setBanner({ error: "", success: res.message }); setForm(BLANK); setShowForm(false); load();
    } catch (err) { const p = extractApiErrors(err); setErrors(p.fields || {}); setBanner({ error: p.general, success: "" }); }
  };
  const Err = ({ k }) => (errors[k] ? <span className="field-error">{[].concat(errors[k]).join(" ")}</span> : null);

  return (
    <div className="form-stack" style={{ gap: 14 }} data-testid="players-manager">
      <div className="row-gap" style={{ justifyContent: "space-between" }}>
        <div><h2 style={{ margin: 0 }}>Players</h2><span className="muted">{count} registered</span></div>
        <button className="btn btn-primary" onClick={() => setShowForm((v) => !v)}>{showForm ? "Close form" : "Register a player"}</button>
      </div>
      {banner.error && <div className="alert alert-error">{banner.error}</div>}
      {banner.success && <div className="alert alert-success">{banner.success}</div>}

      {showForm && (
        <form className="card form-stack" onSubmit={submit}>
          <h3 style={{ margin: 0 }}>New player account <HelpTooltip text="Creates the login and the player profile in one step. Share the password with the player; they can change it after signing in." /></h3>
          <div className="two-col">
            <div className="form-group"><label className="form-label">Full name</label><input className="input" required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /><Err k="full_name" /></div>
            <div className="form-group"><label className="form-label">In-game name</label><input className="input" required value={form.in_game_name} onChange={(e) => setForm({ ...form, in_game_name: e.target.value })} /><Err k="in_game_name" /></div>
          </div>
          <div className="two-col">
            <div className="form-group"><label className="form-label">Username</label><input className="input" required value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} /><Err k="username" /></div>
            <div className="form-group"><label className="form-label">Email</label><input className="input" type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /><Err k="email" /></div>
          </div>
          <div className="two-col">
            <div className="form-group"><label className="form-label">Temporary password</label><input className="input" type="password" required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /><Err k="password" /></div>
            <div className="form-group"><label className="form-label">Contact number (optional)</label><input className="input" value={form.contact_number} onChange={(e) => setForm({ ...form, contact_number: e.target.value })} /></div>
          </div>
          <div className="form-group"><label className="form-label">Games</label>
            <div className="chips" style={{ margin: 0 }}>{GAMES.map((g) => <button type="button" key={g} className={form.preferred_games.includes(g) ? "chip active" : "chip"} onClick={() => toggleGame(g)}>{g}</button>)}</div><Err k="preferred_games" /></div>
          <div><button className="btn btn-primary" type="submit">Create player</button></div>
        </form>
      )}

      <div className="toolbar" style={{ margin: 0 }}>
        <input className="input" placeholder="Search name, username or code…" value={f.search} onChange={setFilter("search")} aria-label="Search players" />
        <select className="select" value={f.game} onChange={setFilter("game")} aria-label="Game"><option value="">All games</option>{GAMES.map((g) => <option key={g}>{g}</option>)}</select>
        <select className="select" value={f.status} onChange={setFilter("status")} aria-label="Status"><option value="">Any status</option><option value="ACTIVE">Active</option><option value="INACTIVE">Inactive</option></select>
      </div>

      <div className="card">
        {loading ? <p className="muted" style={{ margin: 0 }}>Loading…</p> : rows.length === 0 ? <p className="muted" style={{ margin: 0 }}>No players match.</p> : (
          <div className="table-wrap"><table className="table">
            <thead><tr><th>Code</th><th>In-game name</th><th>Account</th><th>Games</th><th>W / L</th><th>Points</th><th>Rank</th><th>Contact</th></tr></thead>
            <tbody>{rows.map((p) => (
              <tr key={p.id}><td className="muted">{p.player_code}</td><td><b>{p.in_game_name}</b></td>
                <td>{p.username}<br /><span className="muted small">{p.email}</span></td>
                <td>{(p.preferred_games || []).join(", ") || "—"}</td><td>{p.total_wins} / {p.total_losses}</td>
                <td>{p.global_points}</td><td>{p.global_rank ?? "—"}</td><td className="muted small">{p.contact_details || "—"}</td></tr>))}</tbody>
          </table></div>)}
        <Pagination page={page} count={count} onChange={setPage} />
      </div>
      <p className="muted small" style={{ margin: 0 }}>Player profiles are also public at <Link to="/leaderboard">the leaderboard</Link>.</p>
    </div>
  );
}
