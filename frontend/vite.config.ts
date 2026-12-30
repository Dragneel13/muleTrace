import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwind from "@tailwindcss/vite";
export default defineConfig({
  plugins: [react(), tailwind()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    proxy: {
      "/api": {
        target: process.env.UI_TEST
          ? "http://127.0.0.1:18123"
          : "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
});
