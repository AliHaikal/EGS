import React from "react";
import { Link, useLocation } from "react-router-dom";
import { Gamepad2 } from "lucide-react";
import { ComingSoon, GAME_LIST, GameMark, gameStyle } from "./GameArt";

/** Slim bar fixed to the left edge: the Games logo in the top corner, then one button per game. */
export default function GamesRail() {
  const { pathname } = useLocation();
  return (
    <aside className="games-rail" aria-label="Games">
      <Link to="/games" className={`rail-top${pathname === "/games" ? " active" : ""}`} aria-label="All games">
        <span className="gm-logo gm-logo-lg" aria-hidden="true"><Gamepad2 size={24} strokeWidth={2.4} /></span>
        <span className="rail-label"><b>All games</b><small>Browse every game</small></span>
      </Link>
      <span className="rail-title" aria-hidden="true">GAMES</span>
      <nav className="rail-list" aria-label="Games list">
        {GAME_LIST.map((g) => (
          <Link key={g.slug} to={`/games/${g.slug}`} className={`rail-item${pathname === `/games/${g.slug}` ? " active" : ""}`} style={gameStyle(g.name)} aria-label={g.name}>
            <GameMark game={g.name} size={28} />
            <span className="rail-label"><b>{g.name}</b><small>{g.soon ? "Coming soon" : g.tag}</small></span>
          </Link>
        ))}
      </nav>
    </aside>
  );
}
