import AuthAside from "../../components/AuthAside";
import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { extractApiErrors } from "../../api/authApi";
import HelpTooltip from "../../components/HelpTooltip";
import { useAuth } from "../../context/AuthContext";

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    full_name: "",
    username: "",
    email: "",
    contact_number: "",
    role: "PLAYER",
    password: "",
  });
  const [status, setStatus] = useState({ error: "", success: "", fields: {} });
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setStatus({ error: "", success: "", fields: {} });
    setSubmitting(true);
    try {
      const res = await register(form);
      setStatus({
        error: "",
        success: `${res.message} Redirecting to login...`,
        fields: {},
      });
      setTimeout(() => navigate("/login"), 1200);
    } catch (err) {
      const parsed = extractApiErrors(err);
      setStatus({ error: parsed.general, success: "", fields: parsed.fields });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-wrapper">
      <AuthAside />
      <div className="card">
        <h1 className="page-title">Create your account</h1>
        <p className="muted" style={{ marginTop: 0 }}>
          Pick a role to start. You can browse tournaments without an account.
        </p>

        {status.error && <div className="alert alert-error">{status.error}</div>}
        {status.success && <div className="alert alert-success">{status.success}</div>}

        <form onSubmit={handleSubmit} className="form-stack">
          <div className="form-group">
            <label className="form-label" htmlFor="reg-name">
              Full Name
            </label>
            <input
              id="reg-name"
              autoComplete="name"
              className="input"
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              required
            />
            {status.fields.full_name && (
              <span className="field-error">{status.fields.full_name}</span>
            )}
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="reg-user">
              Username
            </label>
            <input
              id="reg-user"
              autoComplete="off"
              className="input"
              value={form.username}
              onChange={(e) => setForm({ ...form, username: e.target.value })}
              required
            />
            {status.fields.username && (
              <span className="field-error">{status.fields.username}</span>
            )}
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="reg-email">
              Email Address
            </label>
            <input
              id="reg-email"
              autoComplete="off"
              type="email"
              className="input"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              required
            />
            {status.fields.email && <span className="field-error">{status.fields.email}</span>}
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="reg-contact">
              Contact Number
            </label>
            <input
              id="reg-contact"
              className="input"
              placeholder="0300-1234567"
              value={form.contact_number}
              onChange={(e) => setForm({ ...form, contact_number: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="reg-role">
              Account Role
              <HelpTooltip text="Players compete in teams/tournaments; Organizers create brackets and submit results; Viewers follow streams." />
            </label>
            <select
              id="reg-role"
              className="select"
              value={form.role}
              onChange={(e) => setForm({ ...form, role: e.target.value })}
            >
              <option value="PLAYER">Player</option>
              <option value="ORGANIZER">Tournament Organizer</option>
              <option value="VIEWER">Viewer</option>
            </select>
            {status.fields.role && <span className="field-error">{status.fields.role}</span>}
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="reg-pw">
              Password
              <HelpTooltip text="Minimum 8 characters including letters and numbers." />
            </label>
            <input
              id="reg-pw"
              type="password"
              autoComplete="new-password"
              className="input"
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              required
            />
            {status.fields.password && (
              <span className="field-error">{status.fields.password}</span>
            )}
            {status.fields.new_password && (
              <span className="field-error">{status.fields.new_password}</span>
            )}
          </div>

          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? "Creating account..." : "Register"}
          </button>
        </form>

        <p className="muted" style={{ marginTop: 16, marginBottom: 0, fontSize: "0.88rem" }}>
          Already registered? <Link to="/login">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
