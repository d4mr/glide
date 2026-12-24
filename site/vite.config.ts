import { resolve } from 'node:path'
import { defineConfig } from 'vite'
import { cloudflare } from '@cloudflare/vite-plugin'
import { build, homeSchema, illustrate } from './pages.ts'

const page = (name: string) => resolve(import.meta.dirname, `${name}.html`)

export default defineConfig({
  plugins: [cloudflare(), {
    name: 'home-schema',
    transformIndexHtml: { order: 'pre', handler: (html, { path }) => path === '/index.html' ? illustrate(html.replace('</head>', `<script type="application/ld+json">${JSON.stringify(homeSchema(html))}</script>\n</head>`)) : html },
  }],
  environments: {
    client: {
      build: {
        rollupOptions: {
          input: { index: page('index'), privacy: page('privacy'), support: page('support'), 404: page('404'), ...build() },
        },
      },
    },
  },
})
