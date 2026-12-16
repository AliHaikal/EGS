import React, { useState } from "react";
import { extractApiErrors } from "../api/authApi";
import { streamsApi } from "../api/coreApi";
import HelpTooltip from "./HelpTooltip";

function Player({ s }) {
  const e = s.embed;
  if (e?.type === "iframe") {
    return <iframe className="player" title={`Stream ${s.id}`} src={e.src} allow="autoplay; encrypted-media; picture-in-picture" allowFullScreen />;
  }
  if (e?.type === "twitch") {
    return <iframe className="player" title={`Stream ${s.id}`} allowFullScreen
      src={`https://player.twitch.tv/?channel=${encodeURIComponent(e.channel)}&parent=${window.location.hostname}&autoplay=false`} />;
  }
  return <a className="btn btn-secondary" href={s.url} target="_blank" rel="noreferrer">Open on {s.platform_label}</a>;
}

/** Public stream list with embedded players, LIVE badges and organizer controls (SRS-94..SRS-104). */
export default function StreamsPanel({ tournamentId, streams, matches, canManage, onChanged }) {
  const [form, setForm] = useState({ url: "", streamer_name: "", match: "" });
  const [msg, setMsg] = useState({ error: "", success: "" });

  const run = async (fn) => {
    setMsg({ error: "", success: "" });
    try { const r = await fn(); setMsg({ error: "", success: r.message }); onChanged(); return true; }
    catch (e) { const p = extractApiErrors(e); setMsg({ error: Object.values(p.fields || {}).flat().join(" ") || p.general, success: "" }); return false; }
  };
  const add = async (e) => {
    e.preventDefault();
    const payload = { tournament: Number(tournamentId), url: form.url, streamer_name: form.streamer_name };
    if (form.match) payload.match = Number(form.match);
    if (await run(() => streamsApi.create(payload))) setForm({ url: "", streamer_name: "", match: "" });
  };

  return (
    <div className="form-stack" style={{ gap: 14 }}>
      {msg.error && <div className="alert alert-error">{msg.error}</div>}
      {msg.success && <div className="alert alert-success">{msg.success}</div>}
      {streams.length === 0 && <div className="card"><p className="muted" style={{ margin: 0 }}>No streams have been linked yet.</p></div>}
      <div className="cards" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(320px, 1fr))" }}>
        {streams.map((s) => {
          const m = matches.find((x) => x.id === s.match);
          return (
            <div key={s.id} className="card form-stack" data-testid={`stream-${s.id}`} style={{ gap: 10 }}>
              <div className="row-gap" style={{ justifyContent: "space-between" }}>
                <b>{s.streamer_name || s.platform_label}</b>
                {s.is_live ? <span className="live-pill" data-testid="live-badge"><i className="dot dot-live" aria-hidden="true" />LIVE · {s.viewer_count} watching</span> : <span className="muted small row-gap" style={{ gap: 7 }}><i className="dot dot-off" aria-hidden="true" />Offline</span>}
              </div>
              <span className="muted small">{s.platform_label}{m ? ` · Match #${m.match_number}: ${m.participant_a?.name || "TBD"} vs ${m.participant_b?.name || "TBD"}` : " · Whole tournament"}</span>
              <Player s={s} />
              {canManage && (
                <div className="row-gap">
                  <button className="btn btn-secondary btn-sm" onClick={() => run(() => streamsApi.toggleLive(s.id))}>{s.is_live ? "Set offline" : "Set LIVE"}</button>
                  <button className="btn btn-secondary btn-sm" onClick={() => run(() => streamsApi.refresh(s.id))}>Check now</button>
                  <button className="btn btn-danger btn-sm" onClick={() => run(() => streamsApi.remove(s.id))}>Remove</button>
                </div>)}
            </div>);
        })}
      </div>
      {canManage && (
        <form className="card form-stack" onSubmit={add}>
          <h3 style={{ margin: 0 }}>Link a stream <HelpTooltip text="Paste a YouTube watch/live/channel link, a Twitch channel link or a Streamlabs link (https only). Pick a match to attach it to one game." /></h3>
          <div className="form-group"><label className="form-label">YouTube, Twitch or Streamlabs link</label>
            <input className="input" required placeholder="https://www.twitch.tv/yourchannel" value={form.url} onChange={(e) => setForm({ ...form, url: e.target.value })} /></div>
          <div className="row-gap">
            <input className="input" style={{ maxWidth: 220 }} placeholder="Streamer name (optional)" value={form.streamer_name} onChange={(e) => setForm({ ...form, streamer_name: e.target.value })} />
            <select className="select" style={{ maxWidth: 300 }} value={form.match} onChange={(e) => setForm({ ...form, match: e.target.value })} aria-label="Match">
              <option value="">Whole tournament</option>
              {matches.map((m) => <option key={m.id} value={m.id}>Match #{m.match_number}: {m.participant_a?.name || "TBD"} vs {m.participant_b?.name || "TBD"}</option>)}
            </select>
            <button className="btn btn-primary" type="submit">Link stream</button>
          </div>
          <span className="muted small">Without YouTube/Twitch API keys the LIVE status is switched by hand (demo mode).</span>
        </form>)}
    </div>
  );
}
