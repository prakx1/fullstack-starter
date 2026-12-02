import { defineConfig } from '@playwright/test'

const apiPort = 18000
const webPort = 15173
const apiURL = `http://127.0.0.1:${apiPort}`
const baseURL = `http://127.0.0.1:${webPort}`

export default defineConfig({
  testDir: './e2e',
  use: { baseURL, browserName: 'chromium' },
  webServer: [
    {
      cwd: '../backend',
      command: `uv run uvicorn app.main:app --host 127.0.0.1 --port ${apiPort}`,
      env: { LLM_API_KEY: '' },
      url: `${apiURL}/api/health`,
    },
    {
      command: `npm run dev -- --host 127.0.0.1 --port ${webPort} --strictPort`,
      env: { API_PROXY_TARGET: apiURL },
      url: baseURL,
    },
  ],
})
