import React, { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search } from "lucide-react";
import { tournamentsApi } from "../api/coreApi";
import { StatusDot } from "./StatusBadge";

const DOT = { ONGOING: "dot-live", UPCOMING: "dot-off", COMPLETED: "dot-done", CANCELLED: "dot-cancel" };

/** Header search: type to see matching tournaments, Enter for the full list, "/" to focus. */
export default function SearchBar() {
  const [q, setQ] = useState("");
  const [rows, setRows] = useState([]);
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const input = useRef(null);
  const navigate = useNavigate();

  useEffect(() => {
    const term = q.trim();
    if (term.length < 2) { setRows([]); return undefined; }
    const t = setTimeout(() => {
      tournamentsApi.list({ search: term, page_size: 5 }).then((d) => setRows(d.results)).catch(() => setRows([]));
    }, 250);
    return () => clearTimeout(t);
  }, [q]);

  useEffect(() => {
    const close = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    const slash = (e) => {
      const tag = (e.target.tagName || "").toLowerCase();
      if (e.key === "/" && !["input", "textarea", "select"].includes(tag)) { e.preventDefault(); input.current?.focus(); }
    };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", slash);
    return () => { document.removeEventListener("mousedown", close); document.removeEventListener("keydown", slash); };
  }, []);

  const go = (path) => { setOpen(false); setQ(""); navigate(path); };
  const submit = (e) => { e.preventDefault(); if (q.trim()) go(`/tournaments?search=${encodeURIComponent(q.trim())}`); };

  return (
    <div className="searchbar" ref={ref}>
      <form onSubmit={submit} role="search">
        <Search size={16} aria-hidden="true" />
        <input ref={input} type="search" value={q} placeholder="Search tournaments" aria-label="Search tournaments"
          onChange={(e) => { setQ(e.target.value); setOpen(true); }} onFocus={() => setOpen(true)} />
        <kbd aria-hidden="true">/</kbd>
      </form>
      {open && q.trim().length >= 2 && (
        <ul className="search-results" role="listbox">
          {rows.length === 0 ? <li className="muted">No tournaments match "{q.trim()}".</li> : rows.map((t) => (
            <li key={t.id} role="option"><button type="button" onClick={() => go(`/tournaments/${t.id}`)}>
              <StatusDot kind={DOT[t.status] || "dot-off"} /><span>{t.name}</span><small>{t.game}</small>
            </button></li>
          ))}
          {rows.length > 0 && <li><button type="button" className="all" onClick={() => go(`/tournaments?search=${encodeURIComponent(q.trim())}`)}>See all results</button></li>}
        </ul>
      )}
    </div>
  );
}
