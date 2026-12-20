import { defineConfig, devices } from '@playwright/test'

// Starts the backend (with its own seeded database) and the frontend, then runs e2e/.
// Stop any dev servers on ports 8000 and 5173 first.
export default defineConfig({
  testDir: './e2e',
  retries: 0, // the seeded games are used up as tests play them
  use: { baseURL: 'http://localhost:5173' },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: [
    {
      cwd: '../backend',
      command: 'python3 ../frontend/e2e/fixtures/seed_db.py && python3 -m uvicorn main:app --port 8000',
      env: { DATABASE_PATH: 'e2e.db', RATE_LIMIT: '100000' },
      url: 'http://localhost:8000/health',
      reuseExistingServer: false,
    },
    {
      command: 'npm run dev',
      url: 'http://localhost:5173',
      reuseExistingServer: false,
    },
  ],
})
