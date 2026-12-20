import Loader from "../../components/Loader";
import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { extractApiErrors } from "../../api/authApi";
import { fmtDate, fmtMoney, formatLabel, leaderboardApi, matchesApi, prizesApi, royaleApi, streamsApi, teamsApi, tournamentsApi } from "../../api/coreApi";
import RoyaleBoard from "../../components/RoyaleBoard";
import RoyaleFinalTable from "../../components/RoyaleFinalTable";
import RoyaleGameForm from "../../components/RoyaleGameForm";
import RoyaleGames from "../../components/RoyaleGames";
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
  const [wait, setWait] = useState([]);
  const navigate = useNavigate();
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
  const [royale, setRoyale] = useState(null);
  const [rday, setRday] = useState(null);
  const [gameForm, setGameForm] = useState(null); // null = closed, {} = new game, {game} = correcting one
  const [confirmFinish, setConfirmFinish] = useState(false);
  const [finalForm, setFinalForm] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(null);
  const firstTab = React.useRef(false);

  const load = useCallback(async () => {
    try {
      const [tour, r, w] = await Promise.all([tournamentsApi.get(id), tournamentsApi.registrations(id), tournamentsApi.waitlist(id)]);
      setT(tour);
      setRegs(r);
      setWait(w);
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
  const isBR = t?.format === "BATTLE_ROYALE";
  const loadExtras = useCallback(async () => {
    try {
      const [b, st, pz, sm, ry] = await Promise.all([
        isBR ? null : matchesApi.bracket(id),
        isBR ? null : leaderboardApi.get({ tournament: id, type: ptype }),
        prizesApi.get(id),
        streamsApi.list({ tournament: id, page_size: 50 }),
        isBR ? royaleApi.get(id, rday) : null,
      ]);
      setBracket(b); setStandings(st); setPrizes(pz); setStreams(sm.results || []); setRoyale(ry);
      setPicked((cur) => {
        if (!cur || !b) return cur;
        const all = [...b.winners, ...b.losers, ...b.grand_final, ...b.round_robin].flatMap((r) => r.matches);
        return all.find((m) => m.id === cur.id) || null;
      });
    } catch { /* tabs show their empty states */ }
  }, [id, ptype, isBR, rday]);

  // Points-table events open on the table once they have started.
  useEffect(() => {
    if (t && !firstTab.current) {
      firstTab.current = true;
      if (t.format === "BATTLE_ROYALE" && t.status !== "UPCOMING") setTab("table");
    }
  }, [t]);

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
      const res = isBR ? await royaleApi.start(id, force) : await matchesApi.generate(id, force);
      setBanner({ error: "", success: res.message });
      setTab(isBR ? "table" : "bracket");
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

  const myTeamIds = myTeams.map((x) => x.id);
  const myReg = regs.find((r) => (r.player_username && r.player_username === user?.username) || (r.team && myTeamIds.includes(r.team)));
  const onWait = wait.some((r) => (r.player_username && r.player_username === user?.username) || (r.team && myTeamIds.includes(r.team)));
  const entryTeam = t.participant_type === "TEAM" ? Number(myReg?.team || teamId) : null;
  const act = async (fn, ...args) => {
    setBanner({ error: "", success: "" });
    try { const res = await fn(id, ...args); setBanner({ error: "", success: res.message }); load(); return res; }
    catch (e) { const pe = extractApiErrors(e); setBanner({ error: pe.fields.team_id || pe.general, success: "" }); }
  };
  const doDuplicate = async () => {
    try { const c = await tournamentsApi.duplicate(id); navigate(`/tournaments/${c.id}`); }
    catch (e) { setBanner({ error: extractApiErrors(e).general, success: "" }); }
  };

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

  const gameSaved = (msg) => { setGameForm(null); setBanner({ error: "", success: msg }); load(); loadExtras(); };
  const doDeleteGame = async () => {
    const g = confirmDelete;
    setConfirmDelete(null);
    try { await royaleApi.removeGame(id, g.number); setBanner({ error: "", success: `Game ${g.number} removed.` }); loadExtras(); }
    catch (e) { setBanner({ error: extractApiErrors(e).general, success: "" }); }
  };
  const tableSaved = (msg) => { setFinalForm(false); setBanner({ error: "", success: msg }); load(); loadExtras(); };
  const doFinish = async () => {
    setConfirmFinish(false);
    try { const res = await royaleApi.finish(id); setBanner({ error: "", success: res.message }); load(); loadExtras(); }
    catch (e) { setBanner({ error: extractApiErrors(e).general || extractApiErrors(e).fields.confirm, success: "" }); }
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
        <div className="row-gap" style={{ gap: 8 }}>
          <StatusBadge status={t.status} />
          {t.event_type === "SCRIM" && <span className="badge badge-scrim">Scrim (practice)</span>}
        </div>
        <h1>{t.name}</h1>
        <p className="muted" style={{ margin: 0 }}>
          <GameName game={t.game} size={20} /> · {formatLabel(t.format)} · organized by {t.organizer_username}
        </p>
      </div>

      {banner.error && <div className="alert alert-error">{banner.error}</div>}
      {banner.success && <div className="alert alert-success">{banner.success}</div>}

      <div className="tabs" role="tablist">
        {(isBR
          ? [["overview", "Overview"], ["table", "Points table"], ["games", "Games"], ...(t.event_type === "SCRIM" ? [] : [["prizes", "Prizes"]]), ["streams", "Streams"]]
          : [["overview", "Overview"], ["bracket", "Bracket"], ["standings", "Standings"], ["prizes", "Prizes"], ["streams", "Streams"]]).map(([k, l]) => (
          <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? "tab active" : "tab"} onClick={() => setTab(k)}>{l}{k === "streams" && streams.some((x) => x.is_live) ? <span className="tab-live"><i className="dot dot-live" aria-hidden="true" /></span> : null}</button>
        ))}
      </div>

      {isBR && tab === "table" && (
        <div className="form-stack" style={{ gap: 14 }}>
          {isOwner && isUpcoming && !finalForm && (
            <div className="card form-stack" style={{ gap: 10 }}>
              <b>How will you run this event?</b>
              <div className="grid-2">
                <div>
                  <p className="muted" style={{ marginTop: 0 }}>Live: enter the points after every game while teams play. Registration closes when you start. <HelpTooltip text="After this the entry list is locked. You then enter each game's places and kills and the points table updates by itself." /></p>
                  <button className="btn btn-primary" onClick={() => generate(false)}>Start live event</button>
                </div>
                <div>
                  <p className="muted" style={{ marginTop: 0 }}>Results only: the event was played offline or is already over. Type each team's final totals once.</p>
                  <button className="btn btn-secondary" onClick={() => setFinalForm(true)} disabled={!royale}>Enter results only</button>
                </div>
              </div>
            </div>
          )}
          {isOwner && t.status === "ONGOING" && !gameForm && !finalForm && (
            <div className="card row-gap" style={{ justifyContent: "space-between" }}>
              <span className="muted">{royale?.final_table ? "A final table was typed in." : royale?.games.length ? `${royale.games.length} game${royale.games.length > 1 ? "s" : ""} posted.` : "No games yet."} {royale?.final_table ? "Edit it or finish the event." : "Enter each game as soon as it ends."}</span>
              <span className="row-gap">
                {royale?.final_table
                  ? <button className="btn btn-secondary" onClick={() => setFinalForm(true)}>Edit final table</button>
                  : <>
                      <button className="btn btn-primary" onClick={() => setGameForm({})} disabled={!royale}>Add game results</button>
                      {!royale?.games.length && <button className="btn btn-secondary" onClick={() => setFinalForm(true)} disabled={!royale}>Enter results only</button>}
                    </>}
                <button className="btn btn-secondary" onClick={() => setConfirmFinish(true)} disabled={!royale?.games.length}>Finish event</button>
              </span>
            </div>
          )}
          {finalForm && royale && <RoyaleFinalTable tournament={t} data={royale} onSaved={tableSaved} onCancel={() => setFinalForm(false)} />}
          {gameForm && royale && <RoyaleGameForm tournament={t} data={royale} game={gameForm.game} onSaved={gameSaved} onCancel={() => setGameForm(null)} />}
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Points table {t.status === "ONGOING" && <span className={live ? "live-pill" : "muted small"}>{live ? <><i className="dot dot-live" aria-hidden="true" />updating live</> : "· refreshes every 10 s"}</span>}</h3>
            <RoyaleBoard data={royale} day={rday} onDay={setRday} />
          </div>
        </div>
      )}

      {isBR && tab === "games" && (
        <div className="form-stack" style={{ gap: 14 }}>
          {gameForm && royale && <RoyaleGameForm tournament={t} data={royale} game={gameForm.game} onSaved={gameSaved} onCancel={() => setGameForm(null)} />}
          <RoyaleGames data={royale} canManage={Boolean(isOwner) && t.status === "ONGOING"}
            onEdit={(g) => { setGameForm({ game: g }); window.scrollTo({ top: 0, behavior: "smooth" }); }} onDelete={setConfirmDelete} />
        </div>
      )}

      {!isBR && tab === "bracket" && (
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

      {!isBR && tab === "standings" && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Standings {t.status === "ONGOING" && <span className={live ? "live-pill" : "muted small"}>{live ? <><i className="dot dot-live" aria-hidden="true" />updating live</> : "· refreshes every 10 s"}</span>}</h3>
          {standings ? <StandingsTable rows={standings.results} pending={standings.pending} />
            : <p className="muted" style={{ margin: 0 }}>Loading…</p>}
        </div>
      )}

      {tab === "streams" && (
        <StreamsPanel tournamentId={id} streams={streams}
          matches={isBR ? [] : [...(bracket?.winners || []), ...(bracket?.losers || []), ...(bracket?.grand_final || []), ...(bracket?.round_robin || [])].flatMap((r) => r.matches).filter((m) => !m.is_bye)}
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
      {isBR && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>How points work</h3>
          <p className="muted" style={{ marginTop: 0 }}>
            Every game, each team earns points for its finishing place plus {t.kill_points} point{t.kill_points === 1 ? "" : "s"} per kill. The team with the most points over all games wins.
            {t.event_type === "SCRIM" ? " This is a scrim: one day of practice, with no prizes and no effect on rankings." : ""}
          </p>
          <div className="table-wrap"><table className="table" style={{ maxWidth: 420 }}>
            <thead><tr><th>Place</th><th className="num">Points</th></tr></thead>
            <tbody>
              {Object.entries(t.placement_points).sort((a, b) => a[0] - b[0]).map(([p, v]) => <tr key={p}><td>{p === "1" ? "1st (winner winner chicken dinner)" : `#${p}`}</td><td className="num">{v}</td></tr>)}
              <tr><td>All other places</td><td className="num">0</td></tr>
            </tbody>
          </table></div>
        </div>
      )}
      <div className="card kv">
        {t.event_type !== "SCRIM" && <div><span>Prize pool</span><b>{fmtMoney(t.prize_pool)}</b></div>}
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
          {alreadyIn ? (
            <div className="row-gap">
              <span className="muted">You are registered{t.checkin_required ? (myReg?.checked_in ? " and checked in" : " but have not checked in yet") : ""}. ✓</span>
              {t.checkin_required && myReg && !myReg.checked_in && <button className="btn btn-primary" onClick={() => act(tournamentsApi.checkIn, entryTeam)}>Check in</button>}
              <button className="btn btn-secondary" onClick={() => act(tournamentsApi.withdraw, entryTeam)}>Withdraw</button>
            </div>)
            : full ? (
              <div className="row-gap">
                <span className="muted">This tournament is full.{wait.length > 0 ? ` ${wait.length} on the waitlist.` : ""}</span>
                {onWait
                  ? <button className="btn btn-secondary" onClick={() => act(tournamentsApi.leaveWaitlist, entryTeam)}>Leave waitlist</button>
                  : (t.participant_type === "SOLO" || myTeams.length > 0) && (
                    <>
                      {t.participant_type === "TEAM" && (
                        <select className="select" style={{ maxWidth: 260 }} value={teamId} onChange={(e) => setTeamId(e.target.value)}>
                          {myTeams.map((x) => <option key={x.id} value={x.id}>{x.name} ({x.member_count} players)</option>)}
                        </select>)}
                      <button className="btn btn-primary" onClick={() => act(tournamentsApi.joinWaitlist, t.participant_type === "TEAM" ? Number(teamId) : null)}>Join waitlist</button>
                    </>)}
              </div>)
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
          {isUpcoming && t.checkin_required && <button className="btn btn-secondary" onClick={() => act(async (i) => { const r = await tournamentsApi.closeCheckin(i); return r; })}>Close check-in</button>}
          <button className="btn btn-secondary" onClick={doDuplicate}>Duplicate</button>
          {(isUpcoming || t.status === "ONGOING") && <button className="btn btn-danger" onClick={() => setConfirmCancel(true)}>Cancel tournament</button>}
        </div>
      )}

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Registered entries ({regs.length})</h3>
        {regs.length === 0 ? <p className="muted" style={{ margin: 0 }}>No one has registered yet.</p> : (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>#</th><th>Entry</th><th>Registered</th>{t.checkin_required && <th>Check-in</th>}</tr></thead>
              <tbody>
                {regs.map((r, i) => (
                  <tr key={r.id}>
                    <td>{i + 1}</td>
                    <td>{r.team ? <Link to={`/teams/${r.team}`}>{r.team_name}</Link> : <Link to={`/players/${r.player}`}>{r.player_username}</Link>}</td>
                    <td>{fmtDate(r.registered_at)}</td>
                    {t.checkin_required && <td>{r.checked_in ? "Checked in" : "Waiting"}</td>}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
        </>
      )}

      {wait.length > 0 && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Waitlist ({wait.length})</h3>
          <ol style={{ margin: 0, paddingLeft: 20 }}>{wait.map((w) => <li key={w.id}>{w.team_name || w.player_username}</li>)}</ol>
        </div>
      )}

      {confirmForce && (
        <ConfirmModal title="Close registration now?" confirmLabel={isBR ? "Close and start" : "Close and generate"}
          message={`Registration is still open. ${isBR ? "Starting the event" : "Generating the bracket"} now closes it and locks the entry list.`}
          onConfirm={() => generate(true)} onCancel={() => setConfirmForce(false)} />
      )}
      {confirmFinish && (
        <ConfirmModal title="Finish this event?" confirmLabel="Yes, finish it"
          message={`The final placings are locked${t.event_type === "SCRIM" ? "." : ", prizes are awarded and global rankings are updated."} Results can no longer be changed.`}
          onConfirm={doFinish} onCancel={() => setConfirmFinish(false)} />
      )}
      {confirmDelete && (
        <ConfirmModal title={`Delete game ${confirmDelete.number}?`} confirmLabel="Delete game"
          message="Its results are removed and the later games are renumbered. The points table updates."
          onConfirm={doDeleteGame} onCancel={() => setConfirmDelete(null)} />
      )}
      {confirmCancel && (
        <ConfirmModal title="Cancel this tournament?" confirmLabel="Yes, cancel it"
          message="All registered participants will be notified. This cannot be undone."
          onConfirm={doCancel} onCancel={() => setConfirmCancel(false)} />
      )}
    </div>
  );
}
