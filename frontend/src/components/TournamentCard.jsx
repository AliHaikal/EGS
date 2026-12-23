import React from "react";
import { Link } from "react-router-dom";
import { Coins, Users } from "lucide-react";
import { fmtDate, fmtMoney, formatLabel } from "../api/coreApi";
import StatusBadge from "./StatusBadge";
import { useTilt } from "./fx";
import Urgency from "./Urgency";
import { GameCover, GameMark, GameName, gameStyle } from "./GameArt";

const THEME = { "PUBG Mobile": "purple", "Free Fire": "orange", Valorant: "red", "COD Mobile": "green" };

export default function TournamentCard({ t }) {
  const tilt = useTilt(5);
  return (
    <Link to={`/tournaments/${t.id}`} className="card t-card" style={gameStyle(t.game)} {...tilt}>
      <div className={`t-banner ${THEME[t.game] || "purple"}`}>
        <GameCover game={t.game} />
        <StatusBadge status={t.status} />
        <GameMark game={t.game} size={52} />
      </div>
      <div className="t-body">
        <h3>{t.name}</h3>
        {t.event_type === "SCRIM" && <span className="badge badge-scrim">Scrim</span>}
        <p className="muted"><GameName game={t.game} /> · {formatLabel(t.format)}</p>
        <div className="t-meta">
          {t.event_type !== "SCRIM" && <span><Coins size={14} /> {fmtMoney(t.prize_pool)}</span>}
          <span><Users size={14} /> {t.registered_count}/{t.max_participants}</span>
        </div>
        <Urgency t={t} />
        <p className="muted small">Starts {fmtDate(t.start_date)}</p>
      </div>
    </Link>
  );
}
