import React, { useEffect, useRef, useState } from "react";
import { ChevronDown } from "lucide-react";

/** Styled dropdown (listbox). Arrow keys, Enter, Escape and click-outside all work. */
export default function Dropdown({ value, onChange, options, label = "Select" }) {
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const ref = useRef(null);
  const current = options.find((o) => o.value === value);

  useEffect(() => {
    const close = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  const pick = (o) => { onChange(o.value); setOpen(false); };
  const onKey = (e) => {
    if (e.key === "Escape") return setOpen(false);
    if (e.key === "ArrowDown") { e.preventDefault(); setOpen(true); setActive((a) => Math.min(a + 1, options.length - 1)); }
    if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
    if ((e.key === "Enter" || e.key === " ") && open) { e.preventDefault(); pick(options[active]); }
  };

  return (
    <div className="dropdown" ref={ref} onKeyDown={onKey}>
      <button type="button" className="dropdown-btn" aria-haspopup="listbox" aria-expanded={open} onClick={() => setOpen(!open)}>
        <span>{current ? current.label : label}</span>
        <ChevronDown size={18} className={open ? "chev open" : "chev"} />
      </button>
      {open && (
        <ul className="dropdown-menu" role="listbox">
          {options.map((o, i) => (
            <li key={o.value} role="option" aria-selected={o.value === value}
              className={`${i === active ? "active" : ""} ${o.value === value ? "chosen" : ""}`}
              onMouseEnter={() => setActive(i)} onClick={() => pick(o)}>{o.label}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
