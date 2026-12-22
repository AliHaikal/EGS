import React from "react";
import { Link } from "react-router-dom";

export default function Footer() {
  return (
    <footer className="footer">
      <div className="footer-inner">
        <div className="footer-brand">
          <Link to="/" className="brand"><span className="brand-badge">EGS</span><span>Esport Gaming System</span></Link>
          <p className="muted">Run and follow esports tournaments in one place: brackets, live scores, prizes and streams.</p>
        </div>
        <nav aria-label="Explore"><h4>Explore</h4>
          <Link to="/games">Games</Link><Link to="/tournaments">Tournaments</Link><Link to="/teams">Teams</Link><Link to="/past-events">Past events</Link><Link to="/blog">Blog</Link><Link to="/credits">Credits</Link>
        </nav>
        <nav aria-label="Get started"><h4>Get started</h4>
          <Link to="/register">Create an account</Link><Link to="/login">Sign in</Link><Link to="/help">Help and FAQ</Link>
        </nav>
        <div><h4>About</h4><p className="muted small">Final year project, FUUAST Islamabad.<br />Built by Ali Abdullah and Tasbeeha Talat.<br />Supervisor: Ms. Saba Asif.</p></div>
      </div>
      <div className="footer-base"><span>© {new Date().getFullYear()} EGS</span><span className="muted">Made for the Pakistani gaming community</span></div>
    </footer>
  );
}
