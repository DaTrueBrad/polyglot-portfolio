// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: true },
  css: ['~/assets/css/main.css'],
  vue: {
    compilerOptions: {
      // Treat all tags with a dash as custom elements
      isCustomElement: (tag) => tag.includes('-')
    }
  }
})
