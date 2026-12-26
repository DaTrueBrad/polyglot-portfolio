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
  },
  routeRules: {
    '/**': {
      headers: {
        'X-Content-Type-Options': 'nosniff',
        'X-Frame-Options': 'DENY',
        'Referrer-Policy': 'strict-origin-when-cross-origin',
        'Permissions-Policy': 'camera=(), microphone=(), geolocation=(self)',
        'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
        'Content-Security-Policy': [
          "default-src 'self'",
          "script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval' https://*.run.app http://localhost:* http://127.0.0.1:*",
          "style-src 'self' 'unsafe-inline'",
          "img-src 'self' data: blob: https://avatars.githubusercontent.com https://*.run.app http://localhost:* http://127.0.0.1:*",
          "media-src 'self' blob: https://*.run.app https://storage.googleapis.com http://localhost:* http://127.0.0.1:*",
          "connect-src 'self' https://*.run.app https://storage.googleapis.com http://localhost:* http://127.0.0.1:* ws://localhost:* ws://127.0.0.1:*",
          "font-src 'self' data:",
          "worker-src 'self' blob:",
          "object-src 'none'",
          "base-uri 'self'",
          "form-action 'self'",
          "frame-ancestors 'none'",
        ].join('; '),
      },
    },
  },
})
