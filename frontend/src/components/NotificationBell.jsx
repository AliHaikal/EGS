import { Bell } from "lucide-react";
import React, { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { notificationsApi } from "../api/coreApi";
import useSocket from "../hooks/useSocket";

const ago = (iso) => {
  const s = Math.max(1, Math.round((Date.now() - new Date(iso)) / 1000));
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)} min ago`;
  if (s < 86400) return `${Math.floor(s / 3600)} h ago`;
  return `${Math.floor(s / 86400)} d ago`;
};

export function linkFor(n) {
  const m = n.metadata || {};
  if (m.tournament_id) return `/tournaments/${m.tournament_id}`;
  if (n.category === "TEAM") return "/player/dashboard";
  return "/notifications";
}

/** Bell with live unread badge and a dropdown of the latest items (SRS-113..SRS-115). */
export default function NotificationBell() {
  const [items, setItems] = useState([]);
  const [unread, setUnread] = useState(0);
  const [open, setOpen] = useState(false);
  const [toast, setToast] = useState(null);
  const box = useRef(null);

  const load = useCallback(async () => {
    try {
      const d = await notificationsApi.list({ page_size: 8 });
      setItems(d.results); setUnread(d.unread_count);
    } catch { /* offline */ }
  }, []);

  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    const close = (e) => { if (box.current && !box.current.contains(e.target)) setOpen(false); };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  const connected = useSocket("/notifications/", {
    auth: true,
    onMessage: (msg) => {
      if (msg.type !== "notification") return;
      setItems((cur) => [msg.payload, ...cur.filter((x) => x.id !== msg.payload.id)].slice(0, 8));
      setUnread((u) => u + 1);
      setToast(msg.payload);
      setTimeout(() => setToast((t) => (t?.id === msg.payload.id ? null : t)), 5000);
    },
  });
  // Safety net while the socket is down.
  useEffect(() => {
    if (connected) return undefined;
    const t = setInterval(load, 30000);
    return () => clearInterval(t);
  }, [connected, load]);

  const markRead = async (n) => {
    if (!n.is_read) {
      setItems((cur) => cur.map((x) => (x.id === n.id ? { ...x, is_read: true } : x)));
      setUnread((u) => Math.max(0, u - 1));
      try { await notificationsApi.read(n.id); } catch { load(); }
    }
    setOpen(false);
  };
  const markAll = async () => {
    await notificationsApi.readAll();
    setItems((cur) => cur.map((x) => ({ ...x, is_read: true }))); setUnread(0);
  };

  return (
    <div className="bell" ref={box}>
      <button type="button" className="bell-btn" aria-label={`Notifications (${unread} unread)`} onClick={() => setOpen((o) => !o)} data-testid="bell">
        <Bell size={18} />
        {unread > 0 && <span className="bell-count" data-testid="bell-count">{unread > 99 ? "99+" : unread}</span>}
      </button>
      {open && (
        <div className="bell-menu" role="menu">
          <div className="bell-head"><b>Notifications</b>
            {unread > 0 && <button type="button" className="link-btn" onClick={markAll}>Mark all read</button>}</div>
          {items.length === 0 ? <p className="muted small" style={{ padding: 14, margin: 0 }}>You are all caught up.</p> : items.map((n) => (
            <Link key={n.id} to={linkFor(n)} className={n.is_read ? "bell-item" : "bell-item unread"} onClick={() => markRead(n)}>
              <b>{n.title}</b><span>{n.message}</span><i>{ago(n.created_at)}</i>
            </Link>
          ))}
          <Link to="/notifications" className="bell-foot" onClick={() => setOpen(false)}>View all</Link>
        </div>
      )}
      {toast && (
        <Link to={linkFor(toast)} className="toast" onClick={() => setToast(null)} data-testid="toast">
          <b>{toast.title}</b><span>{toast.message}</span>
        </Link>
      )}
    </div>
  );
}
