import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// `npm run dev` shows changes at once, using a foss-server on this computer.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/socket.io': { target: 'http://127.0.0.1:8080', ws: true }, '/camera': 'http://127.0.0.1:8080' } },
})
