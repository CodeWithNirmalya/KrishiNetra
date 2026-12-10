import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'

// https://vite.dev/config/
export default defineConfig({
  server: {
    proxy: {
      '/officer': 'http://127.0.0.1:5174',
      '/dashboard': 'http://127.0.0.1:5174',
      '/map': 'http://127.0.0.1:5174',
      '/alerts-risk': 'http://127.0.0.1:5174',
      '/api': 'http://127.0.0.1:5174',
    },
  },
  plugins: [
    react(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['icon.svg'],
      manifest: {
        name: 'KrishiNetra Farmer PWA',
        short_name: 'KrishiNetra',
        description: 'Crop leaf diagnosis for farmers',
        theme_color: '#287a48',
        background_color: '#f3f7f1',
        display: 'standalone',
        start_url: '/',
        scope: '/',
        icons: [
          { src: '/icon.svg', sizes: 'any', type: 'image/svg+xml', purpose: 'any maskable' },
        ],
      },
      workbox: {
        navigateFallback: '/index.html',
        runtimeCaching: [],
      },
    }),
  ],
})
