import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { extractApiErrors } from "../../api/authApi";
import { fmtDate, teamsApi } from "../../api/coreApi";
import ConfirmModal from "../../components/ConfirmModal";
import StatusBadge from "../../components/StatusBadge";
import { useAuth } from "../../context/AuthContext";

/** Team roster + captain controls: invite, remove, disband (SRS-66, SRS-68, SRS-72). */
export default function TeamDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [team, setTeam] = useState(null);
  const [username, setUsername] = useState("");
  const [banner, setBanner] = useState({ error: "", success: "" });
  const [confirm, setConfirm] = useState(null); // {type, member?}

  const load = useCallback(async () => {
    try { setTeam(await teamsApi.get(id)); }
    catch (e) { setBanner({ error: e.response?.status === 404 ? "Team not found." : extractApiErrors(e).general, success: "" }); }
  }, [id]);
  useEffect(() => { load(); }, [load]);

  if (!team) return banner.error ? <div className="card">{banner.error} <Link to="/teams">Back</Link></div> : <p className="muted">Loading…</p>;

  const active = team.status === "ACTIVE";
  const isCaptain = user && team.captain_username === user.username;
  const canManage = active && (isCaptain || user?.role === "ADMIN");
  const me = team.members.find((m) => m.username === user?.username);

  const run = async (fn, okMsg) => {
    setBanner({ error: "", success: "" });
    try { const res = await fn(); setBanner({ error: "", success: res?.message || okMsg }); await load(); return true; }
    catch (e) { const p = extractApiErrors(e); setBanner({ error: p.fields.username || p.general, success: "" }); return false; }
  };

  const invite = async (e) => {
    e.preventDefault();
    if (await run(() => teamsApi.invite(id, username.trim()))) setUsername("");
  };

  const doConfirm = async () => {
    const c = confirm; setConfirm(null);
    if (c.type === "disband") await run(() => teamsApi.disband(id));
    else if (c.type === "remove") await run(() => teamsApi.removeMember(id, c.member.player_id));
    else if (c.type === "leave") { if (await run(() => teamsApi.removeMember(id, c.member.player_id))) navigate("/teams"); }
  };

  return (
    <div className="form-stack" style={{ gap: 18 }}>
      <Link to="/teams" className="muted">← All teams</Link>
      <div className="card">
        <StatusBadge status={team.status} />
        <h1 className="page-title" style={{ marginTop: 10 }}>{team.name}</h1>
        <p className="muted" style={{ margin: 0 }}>{team.game} · 👑 {team.captain_username} · created {fmtDate(team.created_at)}</p>
      </div>

      {banner.error && <div className="alert alert-error">{banner.error}</div>}
      {banner.success && <div className="alert alert-success">{banner.success}</div>}

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Roster ({team.member_count})</h3>
        <div className="table-wrap"><table className="table">
          <thead><tr><th>Player</th><th>In-game name</th><th>ID</th><th>Role</th><th /></tr></thead>
          <tbody>{team.members.map((m) => (
            <tr key={m.player_id}>
              <td><Link to={`/players/${m.player_id}`}>{m.username}</Link></td><td>{m.in_game_name}</td><td>{m.player_code}</td>
              <td>{m.member_role === "CAPTAIN" ? "👑 Captain" : "Member"}</td>
              <td>{active && m.member_role !== "CAPTAIN" && (canManage || me?.player_id === m.player_id) && (
                <button className="btn btn-secondary btn-sm"
                  onClick={() => setConfirm({ type: me?.player_id === m.player_id ? "leave" : "remove", member: m })}>
                  {me?.player_id === m.player_id ? "Leave" : "Remove"}</button>)}</td>
            </tr>))}</tbody>
        </table></div>
      </div>

      {canManage && (
        <div className="grid-2">
          <form className="card form-stack" onSubmit={invite}>
            <h3 style={{ margin: 0 }}>Invite a player</h3>
            <input className="input" required placeholder="Player username" value={username} onChange={(e) => setUsername(e.target.value)} />
            <button className="btn btn-primary">Send invitation</button>
          </form>
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Danger zone</h3>
            <p className="muted">Disbanding notifies all members and frees the team name.</p>
            <button className="btn btn-danger" onClick={() => setConfirm({ type: "disband" })}>Disband team</button>
          </div>
        </div>
      )}

      {confirm && (
        <ConfirmModal
          title={confirm.type === "disband" ? "Disband this team?" : confirm.type === "leave" ? "Leave this team?" : `Remove ${confirm.member.username}?`}
          message={confirm.type === "disband" ? "This cannot be undone." : "They will lose access to the roster."}
          confirmLabel={confirm.type === "disband" ? "Disband" : confirm.type === "leave" ? "Leave" : "Remove"}
          onConfirm={doConfirm} onCancel={() => setConfirm(null)} />
      )}
    </div>
  );
}
