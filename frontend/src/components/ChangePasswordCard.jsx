import React, { useState } from "react";
import { authApi, extractApiErrors } from "../api/authApi";
import HelpTooltip from "./HelpTooltip";

/**
 * Change password form enforcing old-password check, complexity, and difference (SRS-25..28).
 */
export default function ChangePasswordCard() {
  const [form, setForm] = useState({
    current_password: "",
    new_password: "",
    confirm_password: "",
  });
  const [status, setStatus] = useState({ error: "", success: "", fields: {} });
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setStatus({ error: "", success: "", fields: {} });
    setSubmitting(true);
    try {
      const res = await authApi.changePassword(form);
      setStatus({ error: "", success: res.message, fields: {} });
      setForm({ current_password: "", new_password: "", confirm_password: "" });
    } catch (err) {
      const parsed = extractApiErrors(err);
      setStatus({ error: parsed.general, success: "", fields: parsed.fields });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="card">
      <h3 style={{ marginTop: 0 }}>Change Password</h3>
      {status.error && <div className="alert alert-error">{status.error}</div>}
      {status.success && <div className="alert alert-success">{status.success}</div>}

      <form onSubmit={handleSubmit} className="form-stack">
        <div className="form-group">
          <label className="form-label" htmlFor="cp-current">
            Current Password
          </label>
          <input
            id="cp-current"
            type="password"
            className="input"
            value={form.current_password}
            onChange={(e) => setForm({ ...form, current_password: e.target.value })}
            required
          />
          {status.fields.current_password && (
            <span className="field-error">{status.fields.current_password}</span>
          )}
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="cp-new">
            New Password
            <HelpTooltip text="At least 8 characters with both letters and numbers, and different from your current password." />
          </label>
          <input
            id="cp-new"
            type="password"
            className="input"
            value={form.new_password}
            onChange={(e) => setForm({ ...form, new_password: e.target.value })}
            required
          />
          {status.fields.new_password && (
            <span className="field-error">{status.fields.new_password}</span>
          )}
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="cp-confirm">
            Confirm New Password
          </label>
          <input
            id="cp-confirm"
            type="password"
            className="input"
            value={form.confirm_password}
            onChange={(e) => setForm({ ...form, confirm_password: e.target.value })}
            required
          />
          {status.fields.confirm_password && (
            <span className="field-error">{status.fields.confirm_password}</span>
          )}
        </div>

        <button type="submit" className="btn btn-primary" disabled={submitting}>
          {submitting ? "Updating..." : "Update Password"}
        </button>
      </form>
    </div>
  );
}
