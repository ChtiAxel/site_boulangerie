// Regenerates docs/screenshots/*.png from a running stack with demo data (see README).
// Usage: E2E_BASE_URL=http://localhost:5173 node e2e/screenshots.mjs <output-dir>
import { chromium } from '@playwright/test'

const base = process.env.E2E_BASE_URL || 'http://localhost:5173'
const out = process.argv[2] || '../docs/screenshots'
const email = process.env.ADMIN_EMAIL
const password = process.env.ADMIN_PASSWORD

const browser = await chromium.launch()
async function shot(name, width, height, path, { full = false, login = false } = {}) {
  const ctx = await browser.newContext({
    viewport: { width, height },
    locale: 'fr-FR',
    timezoneId: 'Europe/Paris',
    reducedMotion: 'reduce',
  })
  const page = await ctx.newPage()
  if (login) {
    await page.goto(`${base}/admin/connexion`)
    await page.getByLabel('Adresse e-mail').fill(email)
    await page.getByLabel('Mot de passe').fill(password)
    await page.getByRole('button', { name: 'Se connecter' }).click()
    await page.waitForURL('**/admin/produits')
  } else {
    await page.goto(`${base}${path}`)
  }
  await page.waitForLoadState('networkidle')
  await page.evaluate(() => document.fonts.ready)
  await page.screenshot({ path: `${out}/${name}.png`, fullPage: full })
  await ctx.close()
}

await shot('accueil-1440', 1440, 900, '/', { full: true })
await shot('accueil-390', 390, 844, '/')
await shot('catalogue-1440', 1440, 1500, '/produits')
await shot('admin-produits-1440', 1440, 900, '', { login: true })
await browser.close()
