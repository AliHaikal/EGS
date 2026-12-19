import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { teamsApi, tournamentsApi } from "../../api/coreApi";
import { ComingSoon, GAME_LIST, GameCover, GameMark, gameStyle } from "../../components/GameArt";

/** All games in one place. Each tile opens a page with only that game's data. */
export default function GamesPage() {
  const [counts, setCounts] = useState({});

  useEffect(() => {
    GAME_LIST.filter((g) => !g.soon).forEach((g) => {
      Promise.all([
        tournamentsApi.list({ game: g.name, page_size: 1 }).then((d) => d.count).catch(() => null),
        teamsApi.list({ game: g.name, status: "ACTIVE", page_size: 1 }).then((d) => d.count).catch(() => null),
      ]).then(([tournaments, teams]) => setCounts((c) => ({ ...c, [g.slug]: { tournaments, teams } })));
    });
  }, []);

  return (
    <div className="form-stack" style={{ gap: 18 }}>
      <div>
        <h1 className="page-title">Games</h1>
        <p className="muted" style={{ margin: 0 }}>Pick a game to see only its tournaments, teams, rankings and past results.</p>
      </div>
      <div className="grid-2 games-grid">
        {GAME_LIST.map((g, i) => {
          const c = counts[g.slug];
          return (
            <Link key={g.slug} to={`/games/${g.slug}`} className={`game-tile game-tile-lg art-${i % 4}${g.soon ? " is-soon" : ""}`} style={gameStyle(g.name)}>
              <GameCover game={g.name} />
              <GameMark game={g.name} size={84} className="game-glyph" />
              <h3>{g.name}</h3>
              <p>{g.tag}</p>
              {g.soon && <ComingSoon />}
              <p className="small">{g.soon ? "\u00a0" : c ? `${c.tournaments ?? 0} ${c.tournaments === 1 ? "tournament" : "tournaments"} · ${c.teams ?? 0} ${c.teams === 1 ? "team" : "teams"}` : "\u00a0"}</p>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
