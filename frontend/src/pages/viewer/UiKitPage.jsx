import React, { useState } from "react";
import Loader, { Dots, Skeleton } from "../../components/Loader";
import Switch from "../../components/Switch";
import Dropdown from "../../components/Dropdown";
import HelpTooltip from "../../components/HelpTooltip";
import StatusBadge from "../../components/StatusBadge";

const GAMES = [
  { value: "pubg", label: "PUBG Mobile" }, { value: "ff", label: "Free Fire" },
  { value: "val", label: "Valorant" }, { value: "cod", label: "COD Mobile" },
];

export default function UiKitPage() {
  const [on, setOn] = useState(true);
  const [game, setGame] = useState("pubg");
  const [busy, setBusy] = useState(false);
  const spin = () => { setBusy(true); setTimeout(() => setBusy(false), 1800); };
  const glow = (e) => { const r = e.currentTarget.getBoundingClientRect(); e.currentTarget.style.setProperty("--mx", `${e.clientX - r.left}px`); e.currentTarget.style.setProperty("--my", `${e.clientY - r.top}px`); };

  return (
    <div className="form-stack">
      <div><h1 className="page-title">UI kit</h1><p className="muted">Every control and effect used in EGS, in one place. Hover, click and tab through them.</p></div>
      <div className="kit-grid">
        <section className="card"><h3 className="kit-title">Buttons</h3>
          <div className="kit-row"><button className="btn btn-primary">Save changes</button><button className="btn btn-secondary">Cancel</button><button className="btn btn-danger">Delete</button></div>
          <div className="kit-row"><button className="btn btn-glow">Glow</button><button className="btn btn-ghost">Underline</button><button className="btn btn-primary btn-sm">Small</button><button className="btn btn-primary" disabled>Disabled</button></div>
          <div className="kit-row"><button className={busy ? "btn btn-primary is-loading" : "btn btn-primary"} onClick={spin}>{busy ? <><i className="spinner" style={{ width: 16, height: 16, borderWidth: 2, borderColor: "rgba(11,16,38,.3)", borderTopColor: "#0b1026" }} />Saving…</> : "Click to save"}</button></div>
        </section>
        <section className="card"><h3 className="kit-title">Switch, checkbox, radio</h3>
          <div className="kit-row"><Switch id="k1" checked={on} onChange={setOn} label={on ? "Registration open" : "Registration closed"} /></div>
          <div className="kit-row"><label className="row-gap"><input type="checkbox" defaultChecked /> I accept the rules</label><label className="row-gap"><input type="checkbox" /> Email me results</label></div>
          <div className="kit-row"><label className="row-gap"><input type="radio" name="fmt" defaultChecked /> Single elimination</label><label className="row-gap"><input type="radio" name="fmt" /> Round robin</label></div>
        </section>
        <section className="card"><h3 className="kit-title">Dropdown and inputs</h3>
          <div className="form-stack" style={{ gap: 14 }}>
            <Dropdown value={game} onChange={setGame} options={GAMES} label="Choose a game" />
            <input className="input" placeholder="Tournament name" />
            <select className="select" defaultValue="all"><option value="all">Native select</option><option>Upcoming</option><option>Ongoing</option></select>
            <span className="form-label">Entry fee <HelpTooltip text="Shown to players before they register." /></span>
          </div>
        </section>
        <section className="card"><h3 className="kit-title">Loading states</h3>
          <div className="kit-row"><Loader label="Loading tournaments…" /></div>
          <div className="kit-row"><Dots /><span className="muted">Dots</span></div>
          <div className="form-stack" style={{ gap: 10 }}><Skeleton h={22} w="70%" /><Skeleton h={14} /><Skeleton h={14} w="85%" /></div>
        </section>
        <section className="card"><h3 className="kit-title">Status</h3>
          <div className="kit-row"><StatusBadge status="ONGOING" /><StatusBadge status="UPCOMING" /><StatusBadge status="COMPLETED" /><StatusBadge status="CANCELLED" /></div>
          <p className="muted small">Running is a pulsing green dot. Not live yet is a hollow ring. Finished is a grey dot with a tick. Cancelled is a ring with a bar.</p>
        </section>
        <section className="card fx-card" onMouseMove={glow}><h3 className="kit-title">Spotlight card</h3><p className="muted">Move your mouse over this card. A soft lime light follows the cursor.</p></section>
      </div>
    </div>
  );
}
