import React from "react";
import { Link } from "react-router-dom";
import { Gamepad2, ShieldCheck, Trophy, Tv } from "lucide-react";
import { useAuth } from "../../context/AuthContext";

const GAMES = [
  { name: "PUBG Mobile", tag: "Battle Royale Squads" },
  { name: "Free Fire", tag: "Mobile Clash" },
  { name: "Valorant", tag: "5v5 Tactical FPS" },
  { name: "COD Mobile", tag: "Multiplayer & BR" },
];

export default function HomePage() {
  const { isAuthenticated, user, dashboardRoute } = useAuth();

  return (
    <div className="form-stack" style={{ gap: 24 }}>
      <section className="card" style={{ padding: "32px 26px" }}>
        <span className="badge badge-role">Pakistan Esports Ecosystem</span>
        <h1 className="page-title" style={{ fontSize: "2.15rem", marginTop: 12 }}>
          Esport Gaming System (EGS)
        </h1>
        <p className="muted" style={{ maxWidth: 680, lineHeight: 1.6 }}>
          Centralized tournament management for local and regional Pakistani gaming communities:
          automated brackets, verified match results, live leaderboards, prize pools, and embedded
          YouTube, Twitch &amp; Streamlabs broadcasts.
        </p>

        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginTop: 18 }}>
          {isAuthenticated ? (
            <Link to={dashboardRoute} className="btn btn-primary">
              Go to {user.role} Dashboard
            </Link>
          ) : (
            <>
              <Link to="/register" className="btn btn-primary">
                Create Account
              </Link>
              <Link to="/login" className="btn btn-secondary">
                Sign In
              </Link>
            </>
          )}
        </div>
      </section>

      <section className="grid-4">
        {GAMES.map((g) => (
          <div key={g.name} className="card">
            <Gamepad2 size={22} color="#22d3ee" />
            <h3 style={{ margin: "10px 0 4px" }}>{g.name}</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.88rem" }}>
              {g.tag}
            </p>
          </div>
        ))}
      </section>

      <section className="grid-2">
        <div className="card">
          <Trophy size={22} color="#8b5cf6" />
          <h3 style={{ margin: "10px 0 6px" }}>Automated Brackets &amp; Standings</h3>
          <p className="muted" style={{ margin: 0, fontSize: "0.9rem" }}>
            Single Elimination, Double Elimination, and Round Robin brackets with live leaderboard
            recalculation coming in Phase 3 &amp; 4.
          </p>
        </div>
        <div className="card">
          <Tv size={22} color="#22d3ee" />
          <h3 style={{ margin: "10px 0 6px" }}>Live Stream Hub &amp; RBAC Security</h3>
          <p className="muted" style={{ margin: 0, fontSize: "0.9rem" }}>
            <ShieldCheck size={14} style={{ verticalAlign: "-2px", marginRight: 5 }} />
            Role-based JWT authentication, bcrypt hashing, and live YouTube/Twitch status detection.
          </p>
        </div>
      </section>
    </div>
  );
}
