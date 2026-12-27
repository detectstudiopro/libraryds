/* Pantalla de acceso de LibraryDS — pruebas end-to-end con navegador real.
 *
 * Cubren el camino completo: servidor real (backend/app.py) + frontend real
 * (frontend/index.html + auth.js), sin maquetas ni fetch falso.
 * Código propio; sin dependencias de terceros más allá de Playwright.
 */
const { test, expect } = require('@playwright/test');

test('la pantalla de acceso se dibuja con su formulario', async ({ page }) => {
  await page.goto('/');
  await expect(page).toHaveTitle(/LibraryDS/);
  await expect(page.locator('#lds-login')).toBeVisible();
  await expect(page.locator('#lds-login-form')).toBeVisible();
  await expect(page.locator('#lds-login-user')).toBeVisible();
  await expect(page.locator('#lds-login-pass')).toBeVisible();
  await expect(page.locator('#lds-login-btn')).toBeVisible();
  // La aplicación real está detrás, oculta, hasta que hay sesión.
  await expect(page.locator('.app-container')).toBeHidden();
});

test('enviar el formulario vacío avisa sin llamar al servidor', async ({ page }) => {
  await page.goto('/');
  await page.locator('#lds-login-btn').click();
  await expect(page.locator('#lds-login-error')).toHaveText(/\S/);
  // Sigue en la pantalla de acceso: no ha navegado ni entrado.
  await expect(page.locator('#lds-login')).toBeVisible();
});

test('una contraseña incorrecta muestra el error que devuelve el servidor', async ({ page }) => {
  await page.goto('/');
  await page.locator('#lds-login-user').fill('usuario-que-no-existe-e2e');
  await page.locator('#lds-login-pass').fill('clave-tambien-mala-1234');
  await page.locator('#lds-login-btn').click();
  await expect(page.locator('#lds-login-error')).toHaveText(/\S/, { timeout: 15000 });
  await expect(page.locator('#lds-login')).toBeVisible();
});

test('el acceso de invitado entra en la aplicación', async ({ page }) => {
  await page.goto('/');
  await page.locator('#lds-login-free').click();
  // La sesión de invitado se crea en el servidor y la app se revela.
  await expect(page.locator('#lds-login')).toBeHidden({ timeout: 15000 });
  await expect(page.locator('.app-container')).toBeVisible();
});
