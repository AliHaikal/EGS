import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { tournamentsApi } from "../../api/coreApi";
import ChangePasswordCard from "../../components/ChangePasswordCard";
import TournamentCard from "../../components/TournamentCard";
import { useAuth } from "../../context/AuthContext";

export default function OrganizerDashboardPage() {
  const { user } = useAuth();
  const [mine, setMine] = useState([]);

  useEffect(() => {
    tournamentsApi.list({ organizer: user.id }).then((d) => setMine(d.results)).catch(() => setMine([]));
  }, [user.id]);

  return (
    <div className="form-stack" style={{ gap: 20 }}>
      <div className="card">
        <div className="row-gap" style={{ justifyContent: "space-between" }}>
          <div>
            <h1 className="page-title" style={{ margin: 0 }}>Organizer Dashboard</h1>
            <p className="muted" style={{ margin: "6px 0 0" }}>Signed in as <strong>{user?.full_name}</strong>.</p>
          </div>
          <Link to="/organizer/tournaments/new" className="btn btn-primary">+ Create tournament</Link>
        </div>
      </div>

      <h3 style={{ margin: "4px 0" }}>My tournaments ({mine.length})</h3>
      {mine.length === 0 ? <div className="card muted">You have not created a tournament yet.</div>
        : <div className="cards">{mine.map((t) => <TournamentCard key={t.id} t={t} />)}</div>}
      <ChangePasswordCard />
    </div>
  );
}
