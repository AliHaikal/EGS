import React from "react";
import { Link } from "react-router-dom";
import { Coins, Users } from "lucide-react";
import { fmtDate, fmtMoney, formatLabel } from "../api/coreApi";
import StatusBadge from "./StatusBadge";

const THEME = { "PUBG Mobile": "purple", "Free Fire": "orange", Valorant: "red", "COD Mobile": "green" };

export default function TournamentCard({ t }) {
  return (
    <Link to={`/tournaments/${t.id}`} className="card t-card">
      <div className={`t-banner ${THEME[t.game] || "purple"}`}>
        <StatusBadge status={t.status} />
      </div>
      <div className="t-body">
        <h3>{t.name}</h3>
        <p className="muted">{t.game} · {formatLabel(t.format)}</p>
        <div className="t-meta">
          <span><Coins size={14} /> {fmtMoney(t.prize_pool)}</span>
          <span><Users size={14} /> {t.registered_count}/{t.max_participants}</span>
        </div>
        <p className="muted small">Starts {fmtDate(t.start_date)}</p>
      </div>
    </Link>
  );
}
