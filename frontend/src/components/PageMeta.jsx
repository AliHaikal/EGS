import { useEffect } from "react";
import { useLocation } from "react-router-dom";

const SUFFIX = "EGS";
const TITLES = [
  ["/tournaments", "Tournaments"], ["/teams", "Teams"], ["/past-events", "Past events"], ["/blog", "Blog"], ["/credits", "Credits"],
  ["/games", "Games"], ["/leaderboard", "Leaderboard"], ["/help", "Help and FAQ"], ["/login", "Sign in"], ["/register", "Create account"],
  ["/organizer", "Organizer"], ["/player", "Player"], ["/admin", "Admin"],
];

function setDescription(text) {
  let el = document.head.querySelector('meta[name="description"]');
  if (!el) { el = document.createElement("meta"); el.name = "description"; document.head.appendChild(el); }
  el.content = text;
}

/** Sets the tab title (and description) for a page that has its own content. */
export function usePageMeta(title, description) {
  useEffect(() => {
    if (title) document.title = `${title} | ${SUFFIX}`;
    if (description) setDescription(description);
  }, [title, description]);
}

/** Default titles by route, so every tab has a meaningful name. */
export default function RouteTitles() {
  const { pathname } = useLocation();
  useEffect(() => {
    const hit = TITLES.find(([p]) => pathname === p || pathname.startsWith(`${p}/`));
    document.title = hit ? `${hit[1]} | ${SUFFIX}` : "EGS | Esport Gaming System";
  }, [pathname]);
  return null;
}
