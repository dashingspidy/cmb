import react from "@vitejs/plugin-react"
import { defineConfig } from "vite"

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/users": "http://localhost:8000",
      "/documents": "http://localhost:8000",
      "/knowledge": "http://localhost:8000",
    },
  },
})
