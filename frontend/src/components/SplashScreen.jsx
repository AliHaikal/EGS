import React, { useEffect, useState } from "react";

/** Full-screen intro shown once per browser session (skipped for automated browsers). */
export default function SplashScreen() {
  const skip = typeof window === "undefined" || navigator.webdriver || (() => { try { return sessionStorage.getItem("egs_splash") === "1"; } catch { return false; } })();
  const [phase, setPhase] = useState(skip ? "gone" : "show");
  useEffect(() => {
    if (skip) return undefined;
    try { sessionStorage.setItem("egs_splash", "1"); } catch { /* ignore */ }
    const a = setTimeout(() => setPhase("leave"), 1500);
    const b = setTimeout(() => setPhase("gone"), 2050);
    return () => { clearTimeout(a); clearTimeout(b); };
  }, [skip]);
  if (phase === "gone") return null;
  return (
    <div className={`splash ${phase === "leave" ? "splash-leave" : ""}`} role="status" aria-label="Loading EGS">
      <div className="splash-logo"><span className="brand-badge">EGS</span></div>
      <div className="splash-title">Esport Gaming System</div>
      <div className="splash-bar"><i /></div>
      <div className="splash-hint">Getting the arena ready</div>
    </div>
  );
}
