import React from "react";
import ChangePasswordCard from "../../components/ChangePasswordCard";
import { useAuth } from "../../context/AuthContext";

export default function OrganizerDashboardPage() {
  const { user } = useAuth();

  return (
    <div className="form-stack" style={{ gap: 20 }}>
      <div className="card">
        <h1 className="page-title">Organizer Dashboard</h1>
        <p className="muted" style={{ marginBottom: 0 }}>
          Signed in as <strong>{user?.full_name}</strong> ({user?.username}). Tournament creation,
          bracket generation, match scheduling, and streaming controls come in Phases 3–5.
        </p>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Organizer Quick Info</h3>
          <p className="muted">Role: {user?.role}</p>
          <p className="muted">Email: {user?.email}</p>
          <p className="muted">Status: {user?.status}</p>
        </div>
        <ChangePasswordCard />
      </div>
    </div>
  );
}
