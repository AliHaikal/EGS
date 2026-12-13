import React from "react";

const CLASS = {
  UPCOMING: "badge-upcoming",
  ONGOING: "badge-ongoing",
  COMPLETED: "badge-completed",
  CANCELLED: "badge-blocked",
  ACTIVE: "badge-active",
  DISBANDED: "badge-blocked",
};

export default function StatusBadge({ status }) {
  return <span className={`badge ${CLASS[status] || "badge-role"}`}>{status}</span>;
}
