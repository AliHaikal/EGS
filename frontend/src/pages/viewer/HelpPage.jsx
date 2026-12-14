import React from "react";
import { useAuth } from "../../context/AuthContext";
import { FAQ, TOUR } from "../../helpContent";

const ROLES = [["PLAYER", "Players"], ["ORGANIZER", "Organizers"], ["ADMIN", "Admins"], ["VIEWER", "Viewers"]];

/** In-app help: quick guides per role and FAQ (SRS 3.6). The full manual is docs/USER_MANUAL.md. */
export default function HelpPage() {
  const { user } = useAuth();
  return (
    <div className="form-stack" style={{ gap: 18 }}>
      <div className="row-gap" style={{ justifyContent: "space-between" }}>
        <div><h1 className="page-title" style={{ margin: 0 }}>Help</h1><p className="muted" style={{ margin: 0 }}>Quick guides for every role.</p></div>
        {user && <button className="btn btn-secondary" onClick={() => window.dispatchEvent(new Event("egs:replay-tour"))}>Replay the welcome tour</button>}
      </div>
      <div className="grid-2">
        {ROLES.map(([role, label]) => (
          <div key={role} className="card"><h3 style={{ marginTop: 0 }}>{label}{user?.role === role && <span className="badge badge-role" style={{ marginLeft: 8 }}>You</span>}</h3>
            <ol style={{ margin: 0, paddingLeft: 18, display: "grid", gap: 6 }}>
              {TOUR[role].slice(1).map(([title, text]) => <li key={title}><b>{title.replace(/^\d+\.\s*/, "")}.</b> <span className="muted">{text}</span></li>)}
            </ol></div>))}
      </div>
      <div className="card faq"><h3 style={{ marginTop: 0 }}>Frequently asked questions</h3>
        {FAQ.map(([q, a]) => <details key={q}><summary>{q}</summary><p>{a}</p></details>)}</div>
    </div>
  );
}
