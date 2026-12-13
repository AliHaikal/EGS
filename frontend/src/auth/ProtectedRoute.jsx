import React from "react";
import { Navigate, useLocation } from "react-router-dom";
import { ROLE_HOME, useAuth } from "../context/AuthContext";

/**
 * Route guard enforcing authentication and optional RBAC roles (NFR 3.1, SRS-23).
 */
export default function ProtectedRoute({ children, allowedRoles }) {
  const { isAuthenticated, user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="main-container">
        <div className="card">Verifying session...</div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to={ROLE_HOME[user.role] || "/"} replace />;
  }

  return children;
}
