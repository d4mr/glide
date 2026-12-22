import { defineConfig } from 'cf/config'

export default defineConfig({
  accountId: 'a41a8466de6cfbc49087e3063094c1fd',
  worker: {
    name: 'glide-site',
    compatibilityDate: '2026-11-01',
    observability: { enabled: true },
    assets: { notFoundHandling: '404-page' },
    domains: ['glide.d4mr.com'],
  },
})
