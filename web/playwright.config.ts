import { defineConfig } from '@playwright/test'
export default defineConfig({ testDir: 'e2e', timeout: 120_000, expect: { timeout: 45_000 }, workers: 2, use: { baseURL: process.env.BASE_URL ?? 'http://127.0.0.1:8080' } })
