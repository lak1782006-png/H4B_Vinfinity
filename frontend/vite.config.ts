import { defineConfig, loadEnv } from "vite";
import {fileURLToPath} from "node:url";
import react from "@vitejs/plugin-react";

export default defineConfig(({mode})=>({
  publicDir: mode === "live" ? false : "public",
  resolve:{alias:{"@cashapp":fileURLToPath(new URL(loadEnv(mode,process.cwd(),"VITE_").VITE_USE_MOCK==="false"?"./src/LiveApp.tsx":"./src/App.tsx",import.meta.url))}},
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: false,
  },
}));
