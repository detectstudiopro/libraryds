/* Configuración de las pruebas end-to-end de LibraryDS.
 *
 * Patrón de organización (carpeta de pruebas propia + Playwright + CI) tomado
 * de prácticas públicas; el contenido es 100 % código de LibraryDS.
 *
 * El servidor lo arranca el propio Playwright (webServer): el mismo
 * `backend/app.py` de la CI del «arranque de humo», en un puerto aparte para
 * no pisar nada. En local:
 *
 *     LDS_PYTHON=.venv/bin/python npx playwright test
 */
const { defineConfig } = require('@playwright/test');

const PUERTO = Number(process.env.LDS_E2E_PUERTO || 5099);
const PY = process.env.LDS_PYTHON || 'python3';

module.exports = defineConfig({
  testDir: __dirname,
  timeout: 30000,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : 'list',
  use: {
    baseURL: `http://127.0.0.1:${PUERTO}`,
    trace: 'retain-on-failure',
  },
  webServer: {
    command: `${PY} backend/app.py`,
    cwd: '..',
    url: `http://127.0.0.1:${PUERTO}/`,
    env: { LIBRARYDS_PORT: String(PUERTO), PYTHONUNBUFFERED: '1' },
    reuseExistingServer: !process.env.CI,
    timeout: 60000,
  },
});
