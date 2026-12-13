import React from "react";

/** Confirmation dialog for destructive actions (SRS-13, SRS-47). */
export default function ConfirmModal({ title, message, confirmLabel = "Confirm", onConfirm, onCancel }) {
  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-card">
        <h3 style={{ marginTop: 0 }}>{title}</h3>
        <p className="muted">{message}</p>
        <div className="row-gap">
          <button className="btn btn-danger" onClick={onConfirm}>{confirmLabel}</button>
          <button className="btn btn-secondary" onClick={onCancel}>Go back</button>
        </div>
      </div>
    </div>
  );
}
