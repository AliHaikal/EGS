import React, { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Heart, Trophy } from "lucide-react";
import { archiveApi } from "../../api/coreApi";
import { GameName } from "../../components/GameArt";

const initials = (n) => n.split(/[\s&]+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join("").toUpperCase();
const year = (iso) => (iso ? new Date(iso).getFullYear() : "");

/** Thank-you page. Organizers are grouped from the archive itself, so a name appears here only if their results are on the site. */
export default function CreditsPage() {
  const [events, setEvents] = useState(null);
  useEffect(() => { archiveApi.list({ page_size: 100 }).then((d) => setEvents(d.results || [])).catch(() => setEvents([])); }, []);
  const orgs = useMemo(() => {
    const m = new Map();
    (events || []).forEach((e) => {
      const n = e.organizer_name || "Independent organizers";
      if (!m.has(n)) m.set(n, []);
      m.get(n).push(e);
    });
    return [...m.entries()].map(([name, list]) => ({ name, list })).sort((a, b) => b.list.length - a.list.length);
  }, [events]);

  return (
    <div className="form-stack" style={{ gap: 22 }}>
      <header className="page-head">
        <span className="kicker">Credits</span>
        <h1 className="page-title">The people behind the results</h1>
        <p className="muted" style={{ maxWidth: 680 }}>
          The Past events archive is made of real results that esports organizers shared with us so the community has a permanent record.
          Thank you for trusting a student project with your data.
        </p>
      </header>

      {events === null && <div className="skeleton t-skel" style={{ height: 200 }} />}
      <div className="credit-grid">
        {orgs.map((o) => (
          <section key={o.name} className="card credit">
            <div className="credit-head">
              <span className="credit-avatar" aria-hidden="true">{initials(o.name)}</span>
              <div><h2>{o.name}</h2><span className="muted small">{o.list.length} {o.list.length === 1 ? "event" : "events"} contributed</span></div>
            </div>
            <ul className="side-list">
              {o.list.map((e) => (
                <li key={e.id}><Link to={`/past-events/${e.id}`}>
                  <span>{e.name}{e.event_type === "SCRIM" ? " (scrim)" : ""}</span>
                  <small><GameName game={e.game} size={13} /> {year(e.event_date)}</small>
                </Link></li>
              ))}
            </ul>
          </section>
        ))}
      </div>

      <section className="card credit-team">
        <h2><Heart size={20} /> Project team</h2>
        <div className="team-grid">
          <div><b>Ali Abdullah</b><span className="muted">Group leader, full stack development</span></div>
          <div><b>Tasbeeha Talat</b><span className="muted">Team member</span></div>
          <div><b>Ms. Saba Asif</b><span className="muted">Project supervisor, FUUAST Islamabad</span></div>
        </div>
        <p className="muted small" style={{ marginBottom: 0 }}>
          EGS is the final year project of the Bachelor of Computer Science programme at the Federal Urdu University of Arts, Sciences and Technology, Islamabad.
          Game names and logos belong to their respective owners. Want your own events in the archive? <Link to="/register">Create an organizer account</Link> or <Link to="/help">get in touch</Link>.
        </p>
      </section>
      <p className="muted small" style={{ textAlign: "center" }}><Trophy size={14} style={{ verticalAlign: "-2px" }} /> Browse everything they contributed in <Link to="/past-events">Past events</Link>.</p>
    </div>
  );
}
