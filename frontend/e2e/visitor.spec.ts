import { expect, test } from '@playwright/test'

test('home: header status and price tags', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  await expect(page.locator('.open-status .long')).toHaveText(/^(Ouvert|Fermé)/)
  const tags = page.locator('#vitrine .price-tag')
  await expect(tags.first()).toBeVisible()
  await expect(tags.first().locator('.price')).toContainText(/\d/)
})

test('product page shows its allergens', async ({ page }) => {
  await page.goto('/')
  await page
    .locator('#vitrine .price-tag')
    .filter({ hasText: 'Croissant au beurre' })
    .click()
  await expect(page).toHaveURL(/\/produits\/croissant-au-beurre$/)
  await expect(
    page.getByRole('heading', { level: 1, name: 'Croissant au beurre' }),
  ).toBeVisible()
  const allergens = page.getByRole('region', { name: 'Allergènes' })
  await expect(allergens).toContainText('Gluten')
  await expect(allergens).toContainText('Lait')
})

test('catalogue: « Sans gluten » filters the list and the URL', async ({ page }) => {
  await page.goto('/produits')
  const results = page.locator('.results')
  await expect(results.locator('.price-tag').first()).toBeVisible()
  const before = await results.locator('.price-tag').count()
  // The unfiltered list does show the gluten badge somewhere.
  await expect(results.locator('.badge', { hasText: 'Gluten' }).first()).toBeVisible()

  await page.getByRole('button', { name: 'Sans gluten' }).click()
  await expect(page).toHaveURL(/without=gluten/)
  await expect(page.getByRole('button', { name: 'Sans gluten' })).toHaveAttribute(
    'aria-pressed',
    'true',
  )
  // Every demo product contains gluten: the honest result is an empty list, no gluten badge left.
  await expect(
    results.getByText('Aucun produit ne correspond à ces filtres.'),
  ).toBeVisible()
  await expect(results.locator('.badge', { hasText: 'Gluten' })).toHaveCount(0)

  // Same filter on an allergen some products do not contain: a shorter, non-empty list.
  await page.getByRole('button', { name: 'Sans gluten' }).click()
  await page.getByRole('button', { name: 'Sans soja' }).click()
  await expect(page).toHaveURL(/without=soja/)
  // The previous list stays on screen while the next one loads: poll, do not count once.
  await expect.poll(() => results.locator('.price-tag').count()).toBeGreaterThan(0)
  await expect.poll(() => results.locator('.price-tag').count()).toBeLessThan(before)
  await expect(results).not.toHaveAttribute('aria-busy', 'true')
  await expect(results.locator('.badge', { hasText: 'Soja' })).toHaveCount(0)
})
