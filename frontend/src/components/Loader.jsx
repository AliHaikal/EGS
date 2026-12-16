import React from "react";

/** Spinning slash ring + label. Use wherever a page or table is waiting for data. */
export default function Loader({ label = "Loading…", block = false }) {
  return (
    <div className={block ? "loader loader-block" : "loader"} role="status" aria-live="polite">
      <i className="spinner" aria-hidden="true" />
      <span className="muted">{label}</span>
    </div>
  );
}

/** Shimmering placeholder block, e.g. <Skeleton h={18} w="60%" /> */
export function Skeleton({ h = 16, w = "100%" }) {
  return <i className="skeleton" style={{ height: h, width: w }} aria-hidden="true" />;
}

/** Three bouncing dots for short waits (buttons, chat-like states). */
export function Dots() {
  return <span className="dots" aria-hidden="true"><i /><i /><i /></span>;
}
