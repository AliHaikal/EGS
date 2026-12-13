import React, { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { extractApiErrors } from "../../api/authApi";
import { fmtDate, fmtMoney, formatLabel, teamsApi, tournamentsApi } from "../../api/coreApi";
import ConfirmModal from "../../components/ConfirmModal";
import StatusBadge from "../../components/StatusBadge";
import { useAuth } from "../../context/AuthContext";

/** Public tournament page + register / edit / cancel actions (SRS-41, SRS-43, SRS-46, UC-11). */
export default function TournamentDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const [t, setT] = useState(null);
  const [regs, setRegs] = useState([]);
  const [myTeams, setMyTeams] = useState([]);
  const [teamId, setTeamId] = useState("");
  const [banner, setBanner] = useState({ error: "", success: "" });
  const [confirmCancel, setConfirmCancel] = useState(false);
  const [notFound, setNotFound] = useState(false);

  const load = useCallback(async () => {
    try {
      const [tour, r] = await Promise.all([tournamentsApi.get(id), tournamentsApi.registrations(id)]);
      setT(tour);
      setRegs(r);
      if (user?.role === "PLAYER" && tour.participant_type === "TEAM") {
        const teams = await teamsApi.list({ game: tour.game, status: "ACTIVE", page_size: 100 });
        const mine = (teams.results || []).filter((x) => x.captain_username === user.username);
        setMyTeams(mine);
        setTeamId((cur) => cur || String(mine[0]?.id || ""));
      }
    } catch (e) {
      if (e.response?.status === 404) setNotFound(true);
      else setBanner({ error: extractApiErrors(e).general, success: "" });
    }
  }, [id, user]);

  useEffect(() => { load(); }, [load]);

  if (notFound) return <div className="card">Tournament not found. <Link to="/tournaments">Back to tournaments</Link></div>;
  if (!t) return <p className="muted">Loading…</p>;

  const isOwner = user && (user.role === "ADMIN" || user.id === t.organizer);
  const isUpcoming = t.status === "UPCOMING";
  const full = t.registered_count >= t.max_participants;
  const alreadyIn = regs.some((r) => (r.player_username && r.player_username === user?.username)
    || (r.team && myTeams.some((x) => x.id === r.team)));

  const register = async () => {
    setBanner({ error: "", success: "" });
    try {
      const res = await tournamentsApi.register(id, t.participant_type === "TEAM" ? Number(teamId) : null);
      setBanner({ error: "", success: res.message });
      load();
    } catch (e) {
      const p = extractApiErrors(e);
      setBanner({ error: p.fields.team_id || p.general, success: "" });
    }
  };

  const doCancel = async () => {
    setConfirmCancel(false);
    try {
      const res = await tournamentsApi.cancel(id);
      setBanner({ error: "", success: res.message });
      load();
    } catch (e) {
      setBanner({ error: extractApiErrors(e).general, success: "" });
    }
  };

  return (
    <div className="form-stack" style={{ gap: 18 }}>
      <Link to="/tournaments" className="muted">← All tournaments</Link>
      <div className="detail-head card">
        <StatusBadge status={t.status} />
        <h1>{t.name}</h1>
        <p className="muted" style={{ margin: 0 }}>
          {t.game} · {formatLabel(t.format)} · organized by {t.organizer_username}
        </p>
      </div>

      {banner.error && <div className="alert alert-error">{banner.error}</div>}
      {banner.success && <div className="alert alert-success">{banner.success}</div>}

      <div className="card kv">
        <div><span>Prize pool</span><b>{fmtMoney(t.prize_pool)}</b></div>
        <div><span>Entries</span><b>{t.registered_count} / {t.max_participants}</b></div>
        <div><span>Entry type</span><b>{t.participant_type === "TEAM" ? `Teams (max ${t.max_team_size} players)` : "Solo players"}</b></div>
        <div><span>Seeding</span><b>{t.seeding_mode}</b></div>
        <div><span>Registration closes</span><b>{fmtDate(t.registration_deadline)}</b></div>
        <div><span>Starts</span><b>{fmtDate(t.start_date)}</b></div>
        <div><span>Ends</span><b>{fmtDate(t.end_date)}</b></div>
      </div>

      {t.description && <div className="card"><h3 style={{ marginTop: 0 }}>About</h3><p className="muted" style={{ marginBottom: 0 }}>{t.description}</p></div>}

      {user?.role === "PLAYER" && isUpcoming && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Register</h3>
          {alreadyIn ? <p className="muted" style={{ margin: 0 }}>You are already registered for this tournament. ✓</p>
            : full ? <p className="muted" style={{ margin: 0 }}>This tournament is full.</p>
            : t.participant_type === "SOLO" ? <button className="btn btn-primary" onClick={register}>Register as solo player</button>
            : myTeams.length === 0 ? <p className="muted" style={{ margin: 0 }}>You need to be the captain of an active {t.game} team. <Link to="/player/dashboard">Create one</Link>.</p>
            : (
              <div className="row-gap">
                <select className="select" style={{ maxWidth: 260 }} value={teamId} onChange={(e) => setTeamId(e.target.value)}>
                  {myTeams.map((x) => <option key={x.id} value={x.id}>{x.name} ({x.member_count} players)</option>)}
                </select>
                <button className="btn btn-primary" onClick={register}>Register team</button>
              </div>
            )}
        </div>
      )}

      {isOwner && (
        <div className="card row-gap">
          {isUpcoming && <Link to={`/organizer/tournaments/${t.id}/edit`} className="btn btn-secondary">Edit tournament</Link>}
          {(isUpcoming || t.status === "ONGOING") && <button className="btn btn-danger" onClick={() => setConfirmCancel(true)}>Cancel tournament</button>}
        </div>
      )}

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Registered entries ({regs.length})</h3>
        {regs.length === 0 ? <p className="muted" style={{ margin: 0 }}>No one has registered yet.</p> : (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>#</th><th>Entry</th><th>Registered</th></tr></thead>
              <tbody>
                {regs.map((r, i) => (
                  <tr key={r.id}>
                    <td>{i + 1}</td>
                    <td>{r.team ? <Link to={`/teams/${r.team}`}>{r.team_name}</Link> : r.player_username}</td>
                    <td>{fmtDate(r.registered_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {confirmCancel && (
        <ConfirmModal title="Cancel this tournament?" confirmLabel="Yes, cancel it"
          message="All registered participants will be notified. This cannot be undone."
          onConfirm={doCancel} onCancel={() => setConfirmCancel(false)} />
      )}
    </div>
  );
}
