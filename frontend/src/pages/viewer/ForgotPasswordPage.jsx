import AuthAside from "../../components/AuthAside";
import React, { useState } from "react";
import { Link } from "react-router-dom";
import { authApi, extractApiErrors } from "../../api/authApi";
import HelpTooltip from "../../components/HelpTooltip";

/**
 * Two-step Forgot & Reset your password flow via email OTP (SRS-29..SRS-32).
 */
export default function ForgotPasswordPage() {
  const [step, setStep] = useState(1);
  const [email, setEmail] = useState("");
  const [otpCode, setOtpCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [status, setStatus] = useState({ error: "", success: "", fields: {} });
  const [submitting, setSubmitting] = useState(false);

  const handleRequestOtp = async (e) => {
    e.preventDefault();
    setStatus({ error: "", success: "", fields: {} });
    setSubmitting(true);
    try {
      const res = await authApi.forgotPassword(email);
      setStatus({ error: "", success: res.message, fields: {} });
      setStep(2);
    } catch (err) {
      const parsed = extractApiErrors(err);
      setStatus({ error: parsed.general, success: "", fields: parsed.fields });
    } finally {
      setSubmitting(false);
    }
  };

  const handleReset = async (e) => {
    e.preventDefault();
    setStatus({ error: "", success: "", fields: {} });
    setSubmitting(true);
    try {
      const res = await authApi.resetPassword({
        email,
        otp_code: otpCode,
        new_password: newPassword,
        confirm_password: confirmPassword,
      });
      setStatus({ error: "", success: res.message, fields: {} });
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
        <h1 className="page-title">Reset your password</h1>
        <p className="muted" style={{ marginTop: 0 }}>
          {step === 1
            ? "Enter your registered email to receive a 6-digit reset OTP."
            : "Enter the OTP sent to your email (printed in backend console in dev mode)."}
        </p>

        {status.error && <div className="alert alert-error">{status.error}</div>}
        {status.success && <div className="alert alert-success">{status.success}</div>}

        {step === 1 ? (
          <form onSubmit={handleRequestOtp} className="form-stack">
            <div className="form-group">
              <label className="form-label" htmlFor="fp-email">
                Registered Email
              </label>
              <input
                id="fp-email"
                type="email"
                className="input"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
              {status.fields.email && <span className="field-error">{status.fields.email}</span>}
            </div>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Sending OTP..." : "Send Reset OTP"}
            </button>
          </form>
        ) : (
          <form onSubmit={handleReset} className="form-stack">
            <div className="form-group">
              <label className="form-label" htmlFor="fp-otp">
                6-Digit OTP
                <HelpTooltip text="Check the Django backend console output in development mode for your 6-digit OTP." />
              </label>
              <input
                id="fp-otp"
                className="input"
                maxLength={6}
                value={otpCode}
                onChange={(e) => setOtpCode(e.target.value)}
                required
              />
              {status.fields.otp_code && (
                <span className="field-error">{status.fields.otp_code}</span>
              )}
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="fp-new-pw">
                New Password
              </label>
              <input
                id="fp-new-pw"
                type="password"
                className="input"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
              />
              {status.fields.new_password && (
                <span className="field-error">{status.fields.new_password}</span>
              )}
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="fp-confirm-pw">
                Confirm New Password
              </label>
              <input
                id="fp-confirm-pw"
                type="password"
                className="input"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                required
              />
              {status.fields.confirm_password && (
                <span className="field-error">{status.fields.confirm_password}</span>
              )}
            </div>

            <div style={{ display: "flex", gap: 10 }}>
              <button type="submit" className="btn btn-primary" disabled={submitting}>
                {submitting ? "Resetting..." : "Reset your password"}
              </button>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setStep(1)}
              >
                Back
              </button>
            </div>
          </form>
        )}

        <p className="muted" style={{ marginTop: 16, marginBottom: 0, fontSize: "0.88rem" }}>
          <Link to="/login">Return to Login</Link>
        </p>
      </div>
    </div>
  );
}
