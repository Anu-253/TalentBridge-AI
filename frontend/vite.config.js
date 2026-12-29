import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
export default defineConfig({
  base: "/portal/",
  plugins: [react()],
  server: { proxy: { "/auth": "http://127.0.0.1:8000" } },
  build: {
    outDir: "../backend/web",
    emptyOutDir: true,
    rollupOptions: {
      input: ["index.html", "workspace.html", "dashboard.html"],
    },
  },
});
