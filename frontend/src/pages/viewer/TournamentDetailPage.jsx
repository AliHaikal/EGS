import Loader from "../../components/Loader";
import React, { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { extractApiErrors } from "../../api/authApi";
import { fmtDate, fmtMoney, formatLabel, leaderboardApi, matchesApi, prizesApi, streamsApi, teamsApi, tournamentsApi } from "../../api/coreApi";
import ConfirmModal from "../../components/ConfirmModal";
import Bracket from "../../components/Bracket";
import OrganizerMatchPanel from "../../components/OrganizerMatchPanel";
import PrizeEditor from "../../components/PrizeEditor";
import StandingsTable from "../../components/StandingsTable";
import HelpTooltip from "../../components/HelpTooltip";
import StreamsPanel from "../../components/StreamsPanel";
import useSocket from "../../hooks/useSocket";
import StatusBadge from "../../components/StatusBadge";
import { useAuth } from "../../context/AuthContext";
import { GameMark, GameName, gameStyle } from "../../components/GameArt";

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
  const [tab, setTab] = useState("overview");
  const [bracket, setBracket] = useState(null);
  const [standings, setStandings] = useState(null);
  const [prizes, setPrizes] = useState(null);
  const [streams, setStreams] = useState([]);
  const [picked, setPicked] = useState(null);
  const [confirmForce, setConfirmForce] = useState(false);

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

  const ptype = t?.participant_type === "TEAM" ? "team" : "player";
  const loadExtras = useCallback(async () => {
    try {
      const [b, st, pz, sm] = await Promise.all([
        matchesApi.bracket(id),
        leaderboardApi.get({ tournament: id, type: ptype }),
        prizesApi.get(id),
        streamsApi.list({ tournament: id, page_size: 50 }),
      ]);
      setBracket(b); setStandings(st); setPrizes(pz); setStreams(sm.results || []);
      setPicked((cur) => {
        if (!cur) return cur;
        const all = [...b.winners, ...b.losers, ...b.grand_final, ...b.round_robin].flatMap((r) => r.matches);
        return all.find((m) => m.id === cur.id) || null;
      });
    } catch { /* tabs show their empty states */ }
  }, [id, ptype]);

  const status = t?.status;
  // Live updates over WebSocket (SRS-88, SRS-100); polling is only a fallback while it is down.
  const live = useSocket(`/tournaments/${id}/`, {
    onMessage: (msg) => {
      if (msg.type !== "updated") return;
      if (msg.scope.includes("tournament")) load();
      loadExtras();
    },
  });
  useEffect(() => {
    loadExtras();
    if (live || !["UPCOMING", "ONGOING"].includes(status)) return undefined;
    const timer = setInterval(() => { loadExtras(); }, 10000);
    return () => clearInterval(timer);
  }, [loadExtras, status, live]);

  const generate = async (force) => {
    setConfirmForce(false);
    setBanner({ error: "", success: "" });
    try {
      const res = await matchesApi.generate(id, force);
      setBanner({ error: "", success: res.message });
      setTab("bracket");
      load(); loadExtras();
    } catch (e) {
      const p = extractApiErrors(e);
      if (!force && /registration is still open/i.test(p.general || "")) setConfirmForce(true);
      else setBanner({ error: p.general, success: "" });
    }
  };

  if (notFound) return <div className="card">Tournament not found. <Link to="/tournaments">Back to tournaments</Link></div>;
  if (!t) return <Loader block label="Loading tournament…" />;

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
      <div className="detail-head card" style={gameStyle(t.game)}>
        <GameMark game={t.game} size={132} className="head-mark" />
        <StatusBadge status={t.status} />
        <h1>{t.name}</h1>
        <p className="muted" style={{ margin: 0 }}>
          <GameName game={t.game} size={20} /> · {formatLabel(t.format)} · organized by {t.organizer_username}
        </p>
      </div>

      {banner.error && <div className="alert alert-error">{banner.error}</div>}
      {banner.success && <div className="alert alert-success">{banner.success}</div>}

      <div className="tabs" role="tablist">
        {[["overview", "Overview"], ["bracket", "Bracket"], ["standings", "Standings"], ["prizes", "Prizes"], ["streams", "Streams"]].map(([k, l]) => (
          <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? "tab active" : "tab"} onClick={() => setTab(k)}>{l}{k === "streams" && streams.some((x) => x.is_live) ? <span className="tab-live"><i className="dot dot-live" aria-hidden="true" /></span> : null}</button>
        ))}
      </div>

      {tab === "bracket" && (
        <div className="form-stack" style={{ gap: 14 }}>
          {isOwner && isUpcoming && !bracket?.generated && (
            <div className="card row-gap" style={{ justifyContent: "space-between" }}>
              <span className="muted">Seed the registered entries and create the matches. <HelpTooltip text="Closes registration. Single and Double Elimination add byes automatically when the entries are not a power of two." /></span>
              <button className="btn btn-primary" onClick={() => generate(false)}>Generate bracket</button>
            </div>
          )}
          <div className="card"><Bracket data={bracket} selectedId={picked?.id}
            onPick={isOwner && t.status === "ONGOING" ? (m) => setPicked(m) : undefined} /></div>
          {isOwner && picked && t.status === "ONGOING" && (
            <OrganizerMatchPanel match={picked} onClose={() => setPicked(null)} onDone={() => { load(); loadExtras(); }} />
          )}
          {isOwner && t.status === "ONGOING" && !picked && bracket?.generated && <p className="muted small">Click a match to schedule it, start it or submit its result.</p>}
        </div>
      )}

      {tab === "standings" && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Standings {t.status === "ONGOING" && <span className={live ? "live-pill" : "muted small"}>{live ? <><i className="dot dot-live" aria-hidden="true" />updating live</> : "· refreshes every 10 s"}</span>}</h3>
          {standings ? <StandingsTable rows={standings.results} pending={standings.pending} />
            : <p className="muted" style={{ margin: 0 }}>Loading…</p>}
        </div>
      )}

      {tab === "streams" && (
        <StreamsPanel tournamentId={id} streams={streams}
          matches={[...(bracket?.winners || []), ...(bracket?.losers || []), ...(bracket?.grand_final || []), ...(bracket?.round_robin || [])].flatMap((r) => r.matches).filter((m) => !m.is_bye)}
          canManage={Boolean(isOwner) && ["UPCOMING", "ONGOING"].includes(t.status)} onChanged={loadExtras} />
      )}

      {tab === "prizes" && (
        <div className="card form-stack">
          <h3 style={{ margin: 0 }}>Prize distribution · {fmtMoney(t.prize_pool)}</h3>
          {prizes && prizes.rules.length > 0 ? (
            <div className="table-wrap"><table className="table">
              <thead><tr><th>Place</th><th>Share</th><th>Amount</th><th>Awarded to</th></tr></thead>
              <tbody>{prizes.rules.map((r) => {
                const w = prizes.awards.find((a) => a.placement === r.placement);
                return <tr key={r.placement}><td>#{r.placement}</td><td>{Number(r.percentage)}%</td><td>{fmtMoney(r.amount)}</td><td>{w ? <b>{w.name}</b> : <span className="muted">—</span>}</td></tr>;
              })}</tbody>
            </table></div>
          ) : <p className="muted" style={{ margin: 0 }}>No prize distribution has been set.</p>}
          {isOwner && (t.status === "UPCOMING" || t.status === "ONGOING") && (
            <PrizeEditor tournamentId={id} rules={prizes?.rules || []} pool={t.prize_pool} onSaved={loadExtras} />
          )}
        </div>
      )}

      {tab === "overview" && (
        <>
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
        </>
      )}

      {confirmForce && (
        <ConfirmModal title="Close registration now?" confirmLabel="Close and generate"
          message="Registration is still open. Generating the bracket now closes it and locks the entry list."
          onConfirm={() => generate(true)} onCancel={() => setConfirmForce(false)} />
      )}
      {confirmCancel && (
        <ConfirmModal title="Cancel this tournament?" confirmLabel="Yes, cancel it"
          message="All registered participants will be notified. This cannot be undone."
          onConfirm={doCancel} onCancel={() => setConfirmCancel(false)} />
      )}
    </div>
  );
}
