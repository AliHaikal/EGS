import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { extractApiErrors } from "../../api/authApi";
import { fmtMoney, GAMES, playersApi, teamsApi } from "../../api/coreApi";
import ChangePasswordCard from "../../components/ChangePasswordCard";
import HelpTooltip from "../../components/HelpTooltip";
import { useAuth } from "../../context/AuthContext";

/** Player hub: profile (SRS-57..59), team invitations (SRS-67), create team (SRS-62). */
export default function PlayerDashboardPage() {
  const { user } = useAuth();
  const [profile, setProfile] = useState(null);
  const [form, setForm] = useState({ in_game_name: "", preferred_games: [], contact_details: "" });
  const [invites, setInvites] = useState([]);
  const [team, setTeam] = useState({ name: "", game: GAMES[0] });
  const [banner, setBanner] = useState({ error: "", success: "" });

  const load = useCallback(async () => {
    try {
      const [p, inv] = await Promise.all([playersApi.me(), teamsApi.myInvitations()]);
      setProfile(p); setInvites(inv);
      setForm({ in_game_name: p.in_game_name, preferred_games: p.preferred_games, contact_details: p.contact_details });
    } catch (e) { setBanner({ error: extractApiErrors(e).general, success: "" }); }
  }, []);
  useEffect(() => { if (user?.role === "PLAYER") load(); }, [load, user]);

  const act = async (fn) => {
    setBanner({ error: "", success: "" });
    try { const res = await fn(); setBanner({ error: "", success: res.message }); await load(); return true; }
    catch (e) { const p = extractApiErrors(e); setBanner({ error: p.fields.name || p.fields.in_game_name || p.general, success: "" }); return false; }
  };

  const toggleGame = (g) => setForm((f) => ({
    ...f, preferred_games: f.preferred_games.includes(g) ? f.preferred_games.filter((x) => x !== g) : [...f.preferred_games, g],
  }));

  return (
    <div className="form-stack" style={{ gap: 20 }}>
      <div className="card">
        <h1 className="page-title">Player Dashboard</h1>
        <p className="muted" style={{ marginBottom: 0 }}>Welcome back, <strong>{user?.full_name}</strong>.</p>
      </div>
      {banner.error && <div className="alert alert-error">{banner.error}</div>}
      {banner.success && <div className="alert alert-success">{banner.success}</div>}

      {profile && (
        <div className="card kv">
          <div><span>Player ID</span><b>{profile.player_code}</b></div>
          <div><span>Record</span><b>{profile.total_wins}W · {profile.total_losses}L</b></div>
          <div><span>Win rate</span><b>{profile.win_rate}%</b></div>
          <div><span>Global rank</span><b>{profile.global_rank ? `#${profile.global_rank}` : "Unranked"}</b></div>
          <div><span>Points</span><b>{profile.global_points}</b></div>
        </div>
      )}

      {profile && (
        <div className="grid-2">
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Match history</h3>
            {(profile.match_history || []).length === 0 ? <p className="muted" style={{ margin: 0 }}>No matches played yet.</p> : (
              <div className="table-wrap"><table className="table">
                <thead><tr><th></th><th>Opponent</th><th>Score</th><th>Tournament</th></tr></thead>
                <tbody>{profile.match_history.map((h) => (
                  <tr key={h.match_id}><td><span className={h.result === "W" ? "res-w" : "res-l"}>{h.result}</span></td>
                    <td>{h.opponent}</td><td>{h.score || "—"}</td><td><Link to={`/tournaments/${h.tournament_id}`}>{h.tournament}</Link></td></tr>))}</tbody>
              </table></div>)}
          </div>
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Prizes won</h3>
            {(profile.prizes || []).length === 0 ? <p className="muted" style={{ margin: 0 }}>No prizes yet.</p> : (
              <ul className="plain-list">{profile.prizes.map((z) => (
                <li key={`${z.tournament_id}-${z.placement}`}><b>#{z.placement}</b> in <Link to={`/tournaments/${z.tournament_id}`}>{z.tournament}</Link> — {fmtMoney(z.amount)}{z.team ? <span className="muted"> ({z.team})</span> : null}</li>))}</ul>)}
          </div>
        </div>
      )}

      {invites.length > 0 && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Team invitations ({invites.length})</h3>
          {invites.map((i) => (
            <div key={i.id} className="row-gap" style={{ justifyContent: "space-between", padding: "8px 0" }}>
              <span><b>{i.team_name}</b> <span className="muted">({i.game}) · from {i.invited_by_username}</span></span>
              <span className="row-gap">
                <button className="btn btn-primary btn-sm" onClick={() => act(() => teamsApi.respond(i.id, "accept"))}>Accept</button>
                <button className="btn btn-secondary btn-sm" onClick={() => act(() => teamsApi.respond(i.id, "decline"))}>Decline</button>
              </span>
            </div>
          ))}
        </div>
      )}

      <div className="grid-2">
        <form className="card form-stack" onSubmit={(e) => { e.preventDefault(); act(() => playersApi.updateMe(form)); }}>
          <h3 style={{ margin: 0 }}>My profile</h3>
          <div className="form-group"><label className="form-label">In-game name</label>
            <input className="input" required value={form.in_game_name} onChange={(e) => setForm({ ...form, in_game_name: e.target.value })} /></div>
          <div className="form-group"><label className="form-label">Preferred games <HelpTooltip text="Shown on your public profile and used to filter players." /></label>
            <div className="chips">{GAMES.map((g) => (
              <button type="button" key={g} className={form.preferred_games.includes(g) ? "chip active" : "chip"} onClick={() => toggleGame(g)}>{g}</button>))}</div></div>
          <div className="form-group"><label className="form-label">Contact details</label>
            <input className="input" value={form.contact_details} onChange={(e) => setForm({ ...form, contact_details: e.target.value })} /></div>
          <button className="btn btn-primary">Save profile</button>
        </form>

        <div className="form-stack">
          <form className="card form-stack" onSubmit={async (e) => { e.preventDefault(); if (await act(() => teamsApi.create(team))) setTeam({ ...team, name: "" }); }}>
            <h3 style={{ margin: 0 }}>Create a team</h3>
            <input className="input" required placeholder="Team name" value={team.name} onChange={(e) => setTeam({ ...team, name: e.target.value })} />
            <select className="select" value={team.game} onChange={(e) => setTeam({ ...team, game: e.target.value })}>
              {GAMES.map((g) => <option key={g}>{g}</option>)}</select>
            <button className="btn btn-primary">Create (you become captain)</button>
          </form>
          <div className="card">
            <h3 style={{ marginTop: 0 }}>My teams</h3>
            {profile?.teams?.length ? profile.teams.map((t) => (
              <p key={t.id} style={{ margin: "6px 0" }}><Link to={`/teams/${t.id}`}>{t.name}</Link> <span className="muted">· {t.game} · {t.role.toLowerCase()}</span></p>
            )) : <p className="muted" style={{ margin: 0 }}>You are not on a team yet.</p>}
          </div>
        </div>
      </div>
      <ChangePasswordCard />
    </div>
  );
}
