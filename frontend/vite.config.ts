import { defineConfig } from "vite"
import react from "@vitejs/plugin-react"
import tailwind from "@tailwindcss/vite"
import { viteSingleFile } from "vite-plugin-singlefile"
import { fileURLToPath } from "node:url"
const api = ["/status", "/config", "/tree", "/stream", "/download", "/start", "/stop", "/quit", "/watch"]
export default defineConfig({
  plugins: [react(), tailwind(), viteSingleFile()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  build: { outDir: "../RFLoadLibrary/web/static", emptyOutDir: true },
  server: { proxy: Object.fromEntries(api.map((p) => [p, "http://localhost:8089"])) },
})
