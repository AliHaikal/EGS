import React from "react";
import { Clock, Flame, Lock, Users } from "lucide-react";
import { urgency } from "../lib/urgency";

const ICONS = { clock: Clock, flame: Flame, lock: Lock, users: Users };

/** Deadline and slot pressure as an icon plus words. Amber for "soon", stronger for "now", never just a colour. */
export default function Urgency({ t }) {
  const u = urgency(t);
  if (!u) return null;
  const Icon = ICONS[u.icon];
  return <span className={`urgency urgency-${u.level}`}><Icon size={14} aria-hidden="true" /> {u.text}</span>;
}
