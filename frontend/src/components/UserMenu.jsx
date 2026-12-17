import React, { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Bell, ChevronDown, LayoutDashboard, LogOut, Users } from "lucide-react";

/** One avatar button that holds everything personal: dashboard, players, notifications, logout. */
export default function UserMenu({ user, dashboardRoute, onLogout }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  useEffect(() => {
    const close = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    const esc = (e) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("mousedown", close); document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", close); document.removeEventListener("keydown", esc); };
  }, []);
  const staff = ["ORGANIZER", "ADMIN"].includes(user.role);
  return (
    <div className="usermenu" ref={ref}>
      <button type="button" className="avatar-btn" aria-haspopup="menu" aria-expanded={open} aria-label={`Account menu for ${user.username}`} onClick={() => setOpen(!open)}>
        <span className="avatar">{user.username.slice(0, 1).toUpperCase()}</span>
        <span className="avatar-name">{user.username}</span>
        <ChevronDown size={16} className={open ? "chev open" : "chev"} />
      </button>
      {open && (
        <div className="usermenu-pop" role="menu" onClick={() => setOpen(false)}>
          <div className="usermenu-head"><b>{user.username}</b><span className="badge badge-role">{user.role}</span></div>
          {user.role !== "VIEWER" && <Link to={dashboardRoute} role="menuitem"><LayoutDashboard size={16} />Dashboard</Link>}
          {staff && <Link to="/players" role="menuitem"><Users size={16} />Players</Link>}
          <Link to="/notifications" role="menuitem"><Bell size={16} />Notifications</Link>
          <button type="button" role="menuitem" className="logout" onClick={onLogout}><LogOut size={16} />Logout</button>
        </div>
      )}
    </div>
  );
}
