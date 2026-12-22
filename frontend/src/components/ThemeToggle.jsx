import React, { useEffect, useState } from "react";
import { Moon, Sun } from "lucide-react";

const KEY = "egs-theme";
const read = () => { try { return localStorage.getItem(KEY); } catch { return null; } };

/** Sun/moon button. Dark is the default; the choice is remembered on this device. */
export default function ThemeToggle() {
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme || "dark");
  useEffect(() => { document.documentElement.dataset.theme = theme; }, [theme]);
  const flip = () => {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    try { localStorage.setItem(KEY, next); } catch { /* private mode: still switches for this visit */ }
  };
  return (
    <button type="button" className="theme-toggle" onClick={flip} aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"} title={theme === "dark" ? "Light theme" : "Dark theme"}>
      {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
    </button>
  );
}
