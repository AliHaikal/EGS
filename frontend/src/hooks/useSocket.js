import { useEffect, useRef, useState } from "react";
import { getStoredTokens } from "../api/client";

const apiBase = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

// Works with absolute ("https://host/api") and same-origin ("/api") API URLs.
function socketBase() {
  const explicit = import.meta.env.VITE_WS_BASE_URL;
  if (explicit && /^wss?:\/\//.test(explicit)) return explicit.replace(/\/$/, "");
  const abs = /^https?:\/\//.test(apiBase) ? apiBase : `${window.location.origin}${apiBase.startsWith("/") ? "" : "/"}${apiBase}`;
  return abs.replace(/^http/, "ws").replace(/\/api\/?$/, "/ws").replace(/\/$/, "");
}
const WS_BASE = socketBase();

/**
 * Keeps a WebSocket open (reconnects with back-off).
 * `path` like "/notifications/" or "/tournaments/3/"; `auth` adds ?token=<access JWT>.
 */
export default function useSocket(path, { onMessage, auth = false, enabled = true } = {}) {
  const [connected, setConnected] = useState(false);
  const handler = useRef(onMessage);
  handler.current = onMessage;

  useEffect(() => {
    if (!enabled || !path) return undefined;
    let ws; let timer; let stopped = false; let attempt = 0;

    const open = () => {
      const token = auth ? getStoredTokens()?.access : null;
      if (auth && !token) return;
      ws = new WebSocket(`${WS_BASE}${path}${token ? `?token=${encodeURIComponent(token)}` : ""}`);
      ws.onopen = () => { attempt = 0; setConnected(true); };
      ws.onmessage = (e) => { try { handler.current?.(JSON.parse(e.data)); } catch { /* ignore bad frames */ } };
      ws.onclose = () => {
        setConnected(false);
        if (stopped) return;
        attempt += 1;
        timer = setTimeout(open, Math.min(1000 * 2 ** attempt, 15000));
      };
      ws.onerror = () => ws.close();
    };
    open();
    return () => { stopped = true; clearTimeout(timer); ws?.close(); setConnected(false); };
  }, [path, auth, enabled]);

  return connected;
}
