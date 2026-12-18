import React from "react";
import { NavLink } from "react-router-dom";
import { Bell, CircleHelp, History, LayoutDashboard, PlusSquare, Swords, Trophy, Users } from "lucide-react";
import { useAuth } from "../context/AuthContext";

/** Left menu for signed-in work areas (dashboards, players, notifications). */
export default function SidebarLayout({ children }) {
  const { user, dashboardRoute } = useAuth();
  const staff = user && ["ORGANIZER", "ADMIN"].includes(user.role);
  const link = (to, Icon, label, end) => <NavLink to={to} end={end} className="side-link"><Icon size={18} />{label}</NavLink>;
  return (
    <div className="with-sidebar">
      <aside className="sidebar" aria-label="Your workspace">
        <div className="side-title">Your workspace</div>
        {link(dashboardRoute, LayoutDashboard, "Overview", true)}
        {staff && link("/organizer/tournaments/new", PlusSquare, "New tournament")}
        {staff && link("/players", Users, "Player list")}
        {link("/notifications", Bell, "Notifications")}
        <div className="side-title">Browse</div>
        {link("/tournaments", Swords, "All events")}
        {link("/leaderboard", Trophy, "Rankings")}
        {link("/past-events", History, "Past events")}
        {link("/help", CircleHelp, "Help center")}
      </aside>
      <div className="side-content">{children}</div>
    </div>
  );
}
