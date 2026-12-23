import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

// Link previews need absolute URLs. Set VITE_SITE_URL (for example https://egs.example.com) when you deploy.
export default defineConfig(({ mode }) => {
  const site = (loadEnv(mode, process.cwd(), "").VITE_SITE_URL || "").replace(/\/$/, "");
  return {
    plugins: [react(), { name: "site-url", transformIndexHtml: (html) => html.replaceAll("__SITE_URL__", site) }],
    server: { host: "0.0.0.0", port: 5173 },
  };
});
