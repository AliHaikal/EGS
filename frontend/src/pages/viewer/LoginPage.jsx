import AuthAside from "../../components/AuthAside";
import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { extractApiErrors } from "../../api/authApi";
import HelpTooltip from "../../components/HelpTooltip";
import { ROLE_HOME, useAuth } from "../../context/AuthContext";

/**
 * Login page supporting username or email + role-based redirect (SRS-20..SRS-24).
 */
export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const data = await login(identifier, password);
      const target = data.redirect_to || ROLE_HOME[data.user?.role] || "/";
      navigate(target, { replace: true }); // SRS-23
    } catch (err) {
      const parsed = extractApiErrors(err);
      setError(parsed.general);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-wrapper">
      <AuthAside />
      <div className="card">
        <h1 className="page-title">Welcome back</h1>
        <p className="muted" style={{ marginTop: 0 }}>
          Sign in with your username or email.
        </p>

        {error && <div className="alert alert-error">{error}</div>}

        <form onSubmit={handleSubmit} className="form-stack">
          <div className="form-group">
            <label className="form-label" htmlFor="login-id">
              Username or Email
              <HelpTooltip text="You can sign in using either your EGS username or registered email address." />
            </label>
            <input
              id="login-id"
              type="text"
              className="input"
              placeholder="e.g. ali_gamer or ali@egs.local"
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              required
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="login-pw">
              Password
            </label>
            <input
              id="login-pw"
              type="password"
              className="input"
              placeholder="Enter your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? "Signing in..." : "Login"}
          </button>
        </form>

        <div
          style={{
            marginTop: 16,
            display: "flex",
            justifyContent: "space-between",
            fontSize: "0.88rem",
            flexWrap: "wrap",
            gap: 8,
          }}
        >
          <Link to="/forgot-password">Forgot Password?</Link>
          <Link to="/register">New to EGS? Register</Link>
        </div>
      </div>
    </div>
  );
}
