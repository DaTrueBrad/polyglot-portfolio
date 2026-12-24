// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: true },
  css: ['~/assets/css/main.css'],
  app: {
    head: {
      title: 'polyglot/lab — Engineering Playground',
      meta: [
        { name: 'theme-color', content: '#090b0f' },
      ],
      link: [
        { rel: 'icon', type: 'image/svg+xml', href: '/favicon.svg' },
      ],
    },
  },
  runtimeConfig: {
    public: {
      // Overridden at runtime via NUXT_PUBLIC_* env vars
      designSystemUrl: 'http://localhost:8081/design-system.js',
      mlApiUrl: 'http://localhost:8082',
      taskQueueApiUrl: 'http://localhost:8083',
      wasmLabUrl: 'http://localhost:8084',
      code2audioApiUrl: 'http://localhost:8085',
      helloWorldUrl: 'http://localhost:8086',
    }
  },
  vue: {
    compilerOptions: {
      // Treat all tags with a dash as custom elements
      isCustomElement: (tag) => tag.includes('-')
    }
  }
})
