import { defineConfig } from 'vite'
import { resolve } from 'node:path'

export default defineConfig({
  publicDir: 'public',
  define: {
    'process.env.NODE_ENV': JSON.stringify('production'),
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    copyPublicDir: true,
    lib: {
      entry: resolve(import.meta.dirname, 'src/globe.ts'),
      name: 'HelloWorldGlobe',
      fileName: () => 'hello-globe.js',
      formats: ['es'],
    },
    rollupOptions: {
      external: [],
    },
  },
})
