import React from "react";

/**
 * Context-sensitive help tooltip embedded next to form labels and controls (NFR 3.6).
 */
export default function HelpTooltip({ text }) {
  return (
    <span className="tooltip-trigger" title={text} aria-label={text}>
      ?
    </span>
  );
}
