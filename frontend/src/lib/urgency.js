/** How pressing is this tournament? Returns an icon name, a level and plain words, so urgency never depends on colour alone. */
export function urgency(t, now = Date.now()) {
  if (!t || t.status !== "UPCOMING") return null;
  const left = Math.max(t.max_participants - t.registered_count, 0);
  if (left === 0) return { level: "full", icon: "users", text: "Full" };
  const ms = new Date(t.registration_deadline).getTime() - now;
  if (ms <= 0) return { level: "closed", icon: "lock", text: "Registration closed" };
  const hours = Math.floor(ms / 36e5);
  if (hours < 1) return { level: "now", icon: "clock", text: "Closes in under an hour" };
  if (hours < 24) return { level: "now", icon: "clock", text: `Closes in ${hours} ${hours === 1 ? "hour" : "hours"}` };
  const days = Math.ceil(hours / 24);
  if (days <= 3) return { level: "soon", icon: "clock", text: `Closes in ${days} ${days === 1 ? "day" : "days"}` };
  if (left <= Math.max(2, Math.ceil(t.max_participants * 0.2))) return { level: "soon", icon: "flame", text: `Only ${left} ${left === 1 ? "slot" : "slots"} left` };
  return null;
}
