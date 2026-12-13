import React from "react";
import ChangePasswordCard from "../../components/ChangePasswordCard";
import { useAuth } from "../../context/AuthContext";

export default function PlayerDashboardPage() {
  const { user } = useAuth();

  return (
    <div className="form-stack" style={{ gap: 20 }}>
      <div className="card">
        <h1 className="page-title">Player Dashboard</h1>
        <p className="muted" style={{ marginBottom: 0 }}>
          Welcome back, <strong>{user?.full_name}</strong> ({user?.username}). Player profiles,
          team invitations, and tournament registrations will be unlocked here in Phase 3.
        </p>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Account Summary</h3>
          <p className="muted">Role: {user?.role}</p>
          <p className="muted">Email: {user?.email}</p>
          <p className="muted">Status: {user?.status}</p>
        </div>
        <ChangePasswordCard />
      </div>
    </div>
  );
}
