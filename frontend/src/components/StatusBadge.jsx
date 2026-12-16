import React from "react";

// One look for every status: a small dot plus the word.
//   running  -> filled green, softly pulsing
//   not yet  -> hollow ring
//   finished -> filled grey with a tick
//   cancelled-> ring with a bar
const DOT = {
  ONGOING: "dot-live",
  ACTIVE: "dot-live",
  UPCOMING: "dot-off",
  COMPLETED: "dot-done",
  CANCELLED: "dot-cancel",
  DISBANDED: "dot-cancel",
};

export function StatusDot({ kind }) {
  return <i className={`dot ${kind}`} aria-hidden="true" />;
}

export default function StatusBadge({ status }) {
  const kind = DOT[status];
  return (
    <span className={`badge badge-${String(status).toLowerCase()} ${kind ? "" : "badge-role"}`}>
      {kind && <StatusDot kind={kind} />}
      {status}
    </span>
  );
}
