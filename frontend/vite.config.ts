/// <reference types="vitest/config" />
import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";
import { buildCsp, buildDevCsp, securityHeaders } from "./csp.config.ts";

const repoRoot = fileURLToPath(new URL("..", import.meta.url));

/**
 * Dev server (`make dev`, port WEB_PORT) and preview server (`make e2e`), both proxying `/api`
 * to the API on API_PORT. Only the media hosts and ports are read from the root `.env` (or the
 * environment, which wins); nothing from it reaches the bundle.
 */
export default defineConfig(({ mode, command }) => {
  const env = loadEnv(mode, repoRoot, ["MEDIA_", "API_PORT", "WEB_PORT"]);
  const hosts = {
    mediaBaseUrl: env.MEDIA_BASE_URL ?? "",
    mediaAllowedHosts: env.MEDIA_ALLOWED_HOSTS ?? "",
  };
  const webPort = Number(env.WEB_PORT ?? "5273");
  const proxy = {
    "/api": { target: `http://127.0.0.1:${env.API_PORT ?? "8100"}`, changeOrigin: false },
  };
  // Vitest and `vite build` (the web image, which renders its own headers) need no server
  // headers and may run without a .env.
  const noServer = mode === "test" || command === "build";
  return {
    plugins: [react()],
    server: {
      host: "127.0.0.1",
      port: webPort,
      strictPort: true,
      proxy,
      headers: noServer ? {} : securityHeaders(buildDevCsp(hosts)),
    },
    preview: {
      host: "127.0.0.1",
      port: webPort,
      strictPort: true,
      proxy,
      headers: noServer ? {} : securityHeaders(buildCsp(hosts)),
    },
    build: { sourcemap: false },
    test: {
      include: ["src/**/*.test.ts", "scripts/*.test.ts", "*.test.ts"],
      environment: "node",
    },
  };
});
