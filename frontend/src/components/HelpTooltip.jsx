import React, { useId, useState } from "react";

/**
 * Context-sensitive help tooltip (SRS 3.6). Works with hover, keyboard focus and tap.
 */
export default function HelpTooltip({ text }) {
  const id = useId();
  const [open, setOpen] = useState(false);
  return (
    <span className="help-wrap">
      <button type="button" className="tooltip-trigger" aria-label="Help" aria-describedby={open ? id : undefined}
        onMouseEnter={() => setOpen(true)} onMouseLeave={() => setOpen(false)}
        onFocus={() => setOpen(true)} onBlur={() => setOpen(false)}
        onClick={(e) => { e.preventDefault(); setOpen((o) => !o); }}>?</button>
      {open && <span role="tooltip" id={id} className="help-pop">{text}</span>}
    </span>
  );
}
