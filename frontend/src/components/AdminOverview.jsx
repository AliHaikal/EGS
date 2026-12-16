import Loader from "./Loader";
import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { adminApi, fmtMoney } from "../api/coreApi";
import StatusBadge from "./StatusBadge";

const Stat = ({ label, value, hint }) => (
  <div className="stat-card"><span className="stat-value">{value}</span><span className="stat-label">{label}</span>{hint && <span className="muted small">{hint}</span>}</div>
);

function Bars({ items, unit = "" }) {
  const max = Math.max(1, ...items.map((i) => i.value));
  return (
    <div className="bars">
      {items.map((i) => (
        <div key={i.label} className="bar-row"><span className="bar-label">{i.label}</span>
          <div className="bar-track"><div className="bar-fill" style={{ width: `${(i.value / max) * 100}%` }} /></div>
          <b className="bar-num">{i.value}{unit}</b></div>
      ))}
    </div>
  );
}

/** Platform overview for the Admin (live numbers from /api/admin/stats/). */
export default function AdminOverview() {
  const [s, setS] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const load = () => adminApi.stats().then((d) => { setS(d); setError(""); }).catch(() => setError("Could not load the overview."));
    load();
    const t = setInterval(load, 30000);
    return () => clearInterval(t);
  }, []);
  if (error) return <div className="alert alert-error">{error}</div>;
  if (!s) return <Loader block label="Loading overview…" />;
  const max = Math.max(1, ...s.signups_14d.map((d) => d.count));
  return (
    <div className="form-stack" style={{ gap: 16 }} data-testid="admin-overview">
      <div className="stat-grid">
        <Stat label="Users" value={s.users.total} hint={`${s.users.new_7d} new this week · ${s.users.blocked} blocked`} />
        <Stat label="Players" value={s.players} />
        <Stat label="Teams" value={s.teams} />
        <Stat label="Tournaments" value={s.tournaments.total} hint={`${s.tournaments.by_status.ONGOING || 0} ongoing`} />
        <Stat label="Matches" value={s.matches.total} hint={`${s.matches.live} live · ${s.matches.completed} done`} />
        <Stat label="Live streams" value={s.streams_live} />
        <Stat label="Open reports" value={s.reports_open} hint={s.reports_open ? "Needs review" : "All clear"} />
        <Stat label="Prize pools" value={fmtMoney(s.tournaments.prize_pool_total)} hint={`${s.tournaments.registrations} entries`} />
      </div>
      {s.reports_open > 0 && (
        <div className="alert alert-warning">There {s.reports_open === 1 ? "is 1 open report" : `are ${s.reports_open} open reports`}. <Link to="/notifications">Review reports</Link></div>
      )}
      <div className="grid-2">
        <div className="card"><h3 style={{ marginTop: 0 }}>Sign-ups, last 14 days</h3>
          <div className="spark" role="img" aria-label="Daily sign-ups">
            {s.signups_14d.map((d) => (
              <div key={d.date} className="spark-col" title={`${d.date}: ${d.count}`}><div className="spark-bar" style={{ height: `${Math.max(4, (d.count / max) * 100)}%` }} /></div>
            ))}
          </div>
          <p className="muted small" style={{ marginBottom: 0 }}>{s.signups_14d.reduce((a, d) => a + d.count, 0)} new accounts</p></div>
        <div className="card"><h3 style={{ marginTop: 0 }}>Users by role</h3>
          <Bars items={Object.entries(s.users.by_role).map(([label, value]) => ({ label, value }))} /></div>
      </div>
      <div className="grid-2">
        <div className="card"><h3 style={{ marginTop: 0 }}>Tournaments by game</h3>
          {Object.keys(s.tournaments.by_game).length === 0 ? <p className="muted" style={{ margin: 0 }}>No tournaments yet.</p> :
            <Bars items={Object.entries(s.tournaments.by_game).map(([label, value]) => ({ label, value }))} />}</div>
        <div className="card"><h3 style={{ marginTop: 0 }}>Newest tournaments</h3>
          {s.recent_tournaments.length === 0 ? <p className="muted" style={{ margin: 0 }}>Nothing yet.</p> : s.recent_tournaments.map((t) => (
            <div key={t.id} className="inbox-row" style={{ padding: "8px 0" }}><Link to={`/tournaments/${t.id}`}>{t.name}</Link><StatusBadge status={t.status} /></div>))}</div>
      </div>
    </div>
  );
}
