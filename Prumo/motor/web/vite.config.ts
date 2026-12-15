import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
  // react, roteador, consultas e markdown somam ~570 kB (175 kB comprimidos); o MSAL vem à parte
  build: { outDir: "dist", sourcemap: false, chunkSizeWarningLimit: 650 },
  test: { environment: "jsdom", setupFiles: ["./src/teste/preparo.ts"] },
});
