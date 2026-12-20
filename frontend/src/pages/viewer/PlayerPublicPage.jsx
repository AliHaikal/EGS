import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { fmtMoney, publicPlayerApi } from "../../api/coreApi";
import Loader from "../../components/Loader";

/** Shareable player page. Shows results only: never an email, phone or other contact detail. */
export default function PlayerPublicPage() {
  const { id } = useParams();
  const [p, setP] = useState(null);
  const [missing, setMissing] = useState(false);

  useEffect(() => {
    publicPlayerApi.get(id).then(setP).catch(() => setMissing(true));
  }, [id]);

  if (missing) return <div className="card">Player not found. <Link to="/tournaments">Browse tournaments</Link></div>;
  if (!p) return <Loader block label="Loading player…" />;

  const stats = [
    ["Tournaments played", p.tournaments_played], ["Wins", p.wins], ["Losses", p.losses],
    ["Podium finishes", p.podiums], ["Prize money won", fmtMoney(p.prize_money)],
  ];
  return (
    <div className="form-stack" style={{ gap: 18 }}>
      <div className="card">
        <h2 style={{ margin: 0 }}>{p.display_name}</h2>
        <p className="muted" style={{ margin: "4px 0 0" }}>
          {p.player_code}{p.games?.length ? ` · ${p.games.join(", ")}` : ""}
        </p>
        {p.teams.length > 0 && (
          <p style={{ margin: "8px 0 0" }}>Teams: {p.teams.map((t, i) => (
            <span key={t.id}>{i > 0 && ", "}<Link to={`/teams/${t.id}`}>{t.name}</Link> ({t.game})</span>))}</p>
        )}
      </div>
      <div className="card row-gap" style={{ flexWrap: "wrap", gap: 24 }}>
        {stats.map(([label, v]) => <div key={label}><div className="muted small">{label}</div><b style={{ fontSize: 22 }}>{v}</b></div>)}
      </div>
      <div className="card">
        <h3 style={{ marginTop: 0 }}>Recent tournaments</h3>
        {p.recent.length === 0 ? <p className="muted" style={{ margin: 0 }}>No finished tournaments yet.</p> : (
          <div className="table-wrap"><table className="table">
            <thead><tr><th>Tournament</th><th>Game</th><th>Team</th><th>Placed</th></tr></thead>
            <tbody>{p.recent.map((r) => (
              <tr key={r.tournament_id}>
                <td><Link to={`/tournaments/${r.tournament_id}`}>{r.tournament}</Link></td>
                <td>{r.game}</td><td>{r.team || "Solo"}</td><td>{r.placement ? `#${r.placement}` : "-"}</td>
              </tr>))}</tbody>
          </table></div>
        )}
      </div>
    </div>
  );
}
