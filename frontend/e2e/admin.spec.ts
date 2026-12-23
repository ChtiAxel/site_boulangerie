import { execSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'

const here = fileURLToPath(new URL('.', import.meta.url))

// Demo credentials: environment first, then the committed .env.example.
function fromExample(key: string): string {
  if (process.env[key]) return process.env[key] as string
  const text = readFileSync(resolve(here, '../../.env.example'), 'utf8')
  const line = text.split(/\r?\n/).find((l) => l.startsWith(`${key}=`))
  if (!line) throw new Error(`${key} missing from .env.example`)
  return line.slice(key.length + 1).trim()
}

// E2E_RESET_CMD overrides the reset command (isolated stack, or none when run in a container
// that cannot reach docker: set it to an empty string and reset beforehand).
const DEFAULT_RESET = 'docker compose exec -T api python -m app.cli reset-demo'

test.beforeAll(() => {
  const cmd = process.env.E2E_RESET_CMD ?? DEFAULT_RESET
  if (cmd) execSync(cmd, { cwd: resolve(here, '../..'), stdio: 'inherit' })
})

test('baker marks the croissant sold out; the public home shows it', async ({ page }) => {
  await page.goto('/admin/connexion')
  await page.getByLabel('Adresse e-mail').fill(fromExample('ADMIN_EMAIL'))
  await page.getByLabel('Mot de passe').fill(fromExample('ADMIN_PASSWORD'))
  await page.getByRole('button', { name: 'Se connecter' }).click()

  await expect(page).toHaveURL(/\/admin\/produits$/)
  const toggle = page.getByRole('switch', {
    name: 'Épuisé aujourd’hui : Croissant au beurre',
  })
  await expect(toggle).toHaveAttribute('aria-checked', 'false')
  await toggle.click()
  await expect(toggle).toHaveAttribute('aria-checked', 'true')

  await page.goto('/')
  const tag = page
    .locator('#vitrine .price-tag')
    .filter({ hasText: 'Croissant au beurre' })
  await expect(tag).toHaveClass(/is-sold-out/)
  await expect(tag).toContainText('épuisé aujourd’hui')

  await page.goto('/admin/produits')
  await page.getByRole('button', { name: 'Se déconnecter' }).click()
  await expect(page).toHaveURL(/\/admin\/connexion/)
})
