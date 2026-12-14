import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { extractApiErrors } from "../../api/authApi";
import { notificationsApi, reportsApi, tournamentsApi } from "../../api/coreApi";
import { linkFor } from "../../components/NotificationBell";
import Pagination from "../../components/Pagination";
import { useAuth } from "../../context/AuthContext";

const KINDS = [["ISSUE", "Issue / bug"], ["DISPUTE", "Match or tournament dispute"], ["FLAGGED_ACCOUNT", "Flag an account"]];

/** Inbox + report form + Admin review queue (SRS-114, SRS-115, SRS-119, UC-24, UC-26). */
export default function NotificationsPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === "ADMIN";
  const [tab, setTab] = useState("inbox");
  const [page, setPage] = useState(1);
  const [data, setData] = useState({ results: [], count: 0, unread_count: 0 });
  const [reports, setReports] = useState([]);
  const [tournaments, setTournaments] = useState([]);
  const [form, setForm] = useState({ report_type: "ISSUE", description: "", tournament: "", flagged_username: "" });
  const [banner, setBanner] = useState({ error: "", success: "" });
  const [errors, setErrors] = useState({});
  const [notes, setNotes] = useState({});

  const loadInbox = useCallback(async () => {
    try { setData(await notificationsApi.list({ page })); } catch (e) { setBanner({ error: extractApiErrors(e).general, success: "" }); }
  }, [page]);
  const loadReports = useCallback(async () => {
    try { setReports((await reportsApi.list({ page_size: 50 })).results); } catch { /* ignore */ }
  }, []);

  useEffect(() => { loadInbox(); }, [loadInbox]);
  useEffect(() => { loadReports(); tournamentsApi.list({ page_size: 100 }).then((d) => setTournaments(d.results || [])).catch(() => {}); }, [loadReports]);

  const open = async (n) => { if (!n.is_read) { await notificationsApi.read(n.id); loadInbox(); } };
  const markAll = async () => { await notificationsApi.readAll(); loadInbox(); };

  const submit = async (e) => {
    e.preventDefault(); setErrors({}); setBanner({ error: "", success: "" });
    const payload = { report_type: form.report_type, description: form.description };
    if (form.tournament) payload.tournament = Number(form.tournament);
    if (form.report_type === "FLAGGED_ACCOUNT") payload.flagged_username = form.flagged_username;
    try {
      const res = await reportsApi.create(payload);
      setBanner({ error: "", success: res.message });
      setForm({ report_type: "ISSUE", description: "", tournament: "", flagged_username: "" });
      loadReports();
    } catch (err) {
      const p = extractApiErrors(err); setErrors(p.fields || {}); setBanner({ error: p.general, success: "" });
    }
  };
  const review = async (id, status) => {
    try { await reportsApi.review(id, { status, admin_note: notes[id] || "" }); loadReports(); }
    catch (err) { setBanner({ error: extractApiErrors(err).general, success: "" }); }
  };

  return (
    <div className="form-stack" style={{ gap: 16 }}>
      <h1 className="page-title" style={{ margin: 0 }}>Notifications</h1>
      <div className="tabs">
        {[["inbox", `Inbox${data.unread_count ? ` (${data.unread_count})` : ""}`], ["report", "Report a problem"], ...(isAdmin ? [["review", "Review reports"]] : [])].map(([k, l]) => (
          <button key={k} className={tab === k ? "tab active" : "tab"} onClick={() => setTab(k)}>{l}</button>))}
      </div>
      {banner.error && <div className="alert alert-error">{banner.error}</div>}
      {banner.success && <div className="alert alert-success">{banner.success}</div>}

      {tab === "inbox" && (
        <div className="card">
          <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 8 }}>
            <span className="muted">{data.count} notifications</span>
            {data.unread_count > 0 && <button className="btn btn-secondary btn-sm" onClick={markAll}>Mark all read</button>}
          </div>
          {data.results.length === 0 ? <p className="muted" style={{ margin: 0 }}>Nothing here yet.</p> : data.results.map((n) => (
            <Link key={n.id} to={linkFor(n)} onClick={() => open(n)} className={n.is_read ? "inbox-row" : "inbox-row unread"}>
              <div><b>{n.title}</b> <span className="badge badge-role">{n.category}</span><p className="muted" style={{ margin: "2px 0 0" }}>{n.message}</p></div>
              <span className="muted small">{new Date(n.created_at).toLocaleString()}</span>
            </Link>))}
          <Pagination page={page} count={data.count} onChange={setPage} />
        </div>
      )}

      {tab === "report" && (
        <div className="grid-2">
          <form className="card form-stack" onSubmit={submit}>
            <h3 style={{ margin: 0 }}>Tell the administrators</h3>
            <div className="form-group"><label className="form-label">Type</label>
              <select className="select" value={form.report_type} onChange={(e) => setForm({ ...form, report_type: e.target.value })}>
                {KINDS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></div>
            {form.report_type !== "FLAGGED_ACCOUNT" && (
              <div className="form-group"><label className="form-label">Tournament {form.report_type === "ISSUE" && <span className="muted">(optional)</span>}</label>
                <select className="select" value={form.tournament} onChange={(e) => setForm({ ...form, tournament: e.target.value })}>
                  <option value="">—</option>{tournaments.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}</select>
                {errors.tournament && <span className="field-error">{errors.tournament}</span>}</div>)}
            {form.report_type === "FLAGGED_ACCOUNT" && (
              <div className="form-group"><label className="form-label">Username</label>
                <input className="input" value={form.flagged_username} onChange={(e) => setForm({ ...form, flagged_username: e.target.value })} />
                {errors.flagged_username && <span className="field-error">{errors.flagged_username}</span>}</div>)}
            <div className="form-group"><label className="form-label">What happened?</label>
              <textarea className="input" rows={4} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
              {errors.description && <span className="field-error">{errors.description}</span>}</div>
            <button className="btn btn-primary" type="submit">Send report</button>
          </form>
          <div className="card"><h3 style={{ marginTop: 0 }}>My reports</h3>
            {reports.length === 0 ? <p className="muted" style={{ margin: 0 }}>You have not sent any reports.</p> : reports.map((r) => (
              <div key={r.id} className="inbox-row"><div><b>{r.report_type.replace("_", " ")}</b> <span className="badge badge-role">{r.status}</span>
                <p className="muted" style={{ margin: "2px 0 0" }}>{r.description}</p>{r.admin_note && <p className="small" style={{ margin: "2px 0 0" }}>Admin: {r.admin_note}</p>}</div></div>))}
          </div>
        </div>
      )}

      {tab === "review" && isAdmin && (
        <div className="card">
          {reports.length === 0 ? <p className="muted" style={{ margin: 0 }}>No reports.</p> : reports.map((r) => (
            <div key={r.id} className="inbox-row" style={{ alignItems: "flex-start" }}>
              <div style={{ flex: 1 }}>
                <b>{r.report_type.replace("_", " ")}</b> <span className="badge badge-role">{r.status}</span>
                <span className="muted small"> · from {r.reporter_username}{r.tournament_name ? ` · ${r.tournament_name}` : ""}{r.flagged_user_username ? ` · about ${r.flagged_user_username}` : ""}</span>
                <p style={{ margin: "4px 0" }}>{r.description}</p>
                {r.status === "OPEN" ? (
                  <div className="row-gap">
                    <input className="input" style={{ maxWidth: 280 }} placeholder="Note to the reporter (optional)" value={notes[r.id] || ""} onChange={(e) => setNotes({ ...notes, [r.id]: e.target.value })} />
                    <button className="btn btn-primary btn-sm" onClick={() => review(r.id, "RESOLVED")}>Resolve</button>
                    <button className="btn btn-secondary btn-sm" onClick={() => review(r.id, "DISMISSED")}>Dismiss</button>
                  </div>) : <span className="muted small">Reviewed by {r.reviewed_by_username}{r.admin_note ? `: ${r.admin_note}` : ""}</span>}
              </div>
            </div>))}
        </div>
      )}
    </div>
  );
}
