import React, { useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { ArrowRight, ChevronDown, Gamepad2 } from "lucide-react";
import { GAME_LIST, GameMark, gameStyle } from "./GameArt";

/** Games menu for the left of the top bar: one click to any game's page. */
export default function GamesMenu() {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const { pathname } = useLocation();
  useEffect(() => {
    const close = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    const esc = (e) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("mousedown", close); document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", close); document.removeEventListener("keydown", esc); };
  }, []);
  useEffect(() => setOpen(false), [pathname]);

  return (
    <div className="gamesmenu" ref={ref}>
      <button
        type="button"
        className={`nav-link gm-btn${pathname.startsWith("/games") ? " active" : ""}`}
        aria-haspopup="menu" aria-expanded={open}
        onClick={(e) => { e.stopPropagation(); setOpen(!open); }}
      >
        <span className="gm-logo" aria-hidden="true"><Gamepad2 size={17} strokeWidth={2.4} /></span>
        <span>Games</span>
        <ChevronDown size={15} className={open ? "chev open" : "chev"} />
      </button>
      {open && (
        <div className="gamesmenu-pop" role="menu" onClick={() => setOpen(false)}>
          <div className="gm-head">Choose a game</div>
          {GAME_LIST.map((g) => (
            <Link key={g.slug} to={`/games/${g.slug}`} role="menuitem" className="gm-item" style={gameStyle(g.name)}>
              <span className="gm-mark"><GameMark game={g.name} size={26} /></span>
              <span className="gm-text"><b>{g.name}</b><small>{g.tag}</small></span>
            </Link>
          ))}
          <Link to="/games" role="menuitem" className="gm-all">All games <ArrowRight size={15} /></Link>
        </div>
      )}
    </div>
  );
}
