import { fileURLToPath } from 'node:url'
import react from '@vitejs/plugin-react'
import { defineConfig, type Plugin } from 'vite'

const here = (path: string) => fileURLToPath(new URL(path, import.meta.url))

// There's no unit to ask for camera pictures, so the alignment page gets them from the page itself.
const FROM_UNIT = 'href={`/camera/${i}?${frame}`}'
const pictures: Plugin = {
  name: 'pretend-pictures',
  enforce: 'pre',
  transform(code, id) {
    if (!id.endsWith('/src/Setup.tsx')) return
    if (!code.includes(FROM_UNIT)) throw new Error('Setup.tsx asks for its pictures another way now: change ui/try/vite.config.ts too')
    return code.replace(FROM_UNIT, 'href={(frame, (window as unknown as { pretendPictures: string[] }).pretendPictures[i])}')
  },
}

/** The unit's real screen, with a pretend link in place of the one to the unit. Built by `python -m tools.try_page`. */
export default defineConfig({
  root: here('.'),
  base: './',
  plugins: [pictures, react()],
  resolve: { alias: { 'socket.io-client': here('./pretend-link.ts') } },
  build: { outDir: here('./dist'), emptyOutDir: true, assetsInlineLimit: 0, modulePreload: false },
})
