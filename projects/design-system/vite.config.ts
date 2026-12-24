import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

export default defineConfig({
  define: {
    // Standalone browser ES modules do not have a Node `process` global.
    'process.env.NODE_ENV': JSON.stringify('production'),
  },
  plugins: [
    vue({
      template: {
        compilerOptions: {
          isCustomElement: (tag) => tag.includes('-')
        }
      }
    })
  ],
  build: {
    lib: {
      entry: resolve(__dirname, 'src/main.ts'),
      name: 'MyDesignSystem',
      fileName: 'design-system',
      formats: ['es'] 
    },
    rollupOptions: {
      // We are NO LONGER marking vue as external.
      // This will bundle a tiny bit of Vue (mostly component logic)
      // but ensures the library is truly "Plug and Play" without
      // worrying about the host's global namespace.
      external: [], 
      output: {
        globals: {}
      }
    }
  }
})
