// @vitest-environment jsdom
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { ApiError, api } from '@/api/client'
import type { Category, ProductAdmin } from '@/api/types'
import { product } from '@/test-fixtures'
import ProductsAdmin from './ProductsAdmin.vue'

const categories: Category[] = [
  { id: 1, slug: 'pains', name: 'Pains' },
  { id: 2, slug: 'viennoiseries', name: 'Viennoiseries' },
]

function admin(over: Partial<ProductAdmin> = {}): ProductAdmin {
  return {
    ...product(),
    description: '',
    ingredients: '',
    published: true,
    position: 0,
    category_id: 1,
    tag_ids: [],
    ...over,
  }
}

let items: ProductAdmin[]
const wrappers: VueWrapper[] = []

async function mountList() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:p(.*)*', component: ProductsAdmin }],
  })
  await router.push('/admin/produits')
  await router.isReady()
  const w = mount(ProductsAdmin, {
    global: { plugins: [router] },
    attachTo: document.body,
  })
  wrappers.push(w)
  await flushPromises()
  return { w, router }
}

describe('ProductsAdmin', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    document.body.innerHTML = ''
    items = [
      admin({ id: 1, name: 'Baguette', position: 0 }),
      admin({
        id: 2,
        name: 'Pain complet',
        position: 1,
        published: false,
        featured: false,
      }),
      admin({
        id: 3,
        name: 'Croissant',
        category_id: 2,
        category: { slug: 'viennoiseries', name: 'Viennoiseries' },
      }),
    ]
    vi.spyOn(api, 'get').mockImplementation(async (path: string) => {
      if (path === '/admin/products') return items as never
      if (path === '/admin/categories') return categories as never
      throw new Error(path)
    })
  })
  afterEach(() => {
    wrappers.splice(0).forEach((w) => w.unmount())
    vi.restoreAllMocks()
  })

  it('lists products grouped by category with price and badges', async () => {
    const { w } = await mountList()
    expect(w.findAll('h2').map((h) => h.text())).toEqual(['Pains', 'Viennoiseries'])
    const row = w.findAll('tbody tr')[0]
    expect(row.text()).toContain('Baguette')
    expect(row.text()).toContain('1,30 €')
    expect(row.text()).toContain('Vedette')
    expect(w.findAll('tbody tr')[1].text()).toContain('Brouillon')
  })

  it('toggles sold-out optimistically with PUT /admin/products/3/sold-out', async () => {
    let resolve!: (v: unknown) => void
    const send = vi
      .spyOn(api, 'send')
      .mockImplementation(() => new Promise((r) => (resolve = r)) as never)
    const { w } = await mountList()
    const sw = w.get('button[role="switch"][aria-label*="Croissant"]')
    expect(sw.attributes('aria-checked')).toBe('false')
    await sw.trigger('click')
    expect(send).toHaveBeenCalledWith('PUT', '/admin/products/3/sold-out', {
      sold_out: true,
    })
    expect(sw.attributes('aria-checked')).toBe('true') // before the API answers
    resolve(admin({ id: 3, sold_out: true }))
    await flushPromises()
    expect(sw.attributes('aria-checked')).toBe('true')
    expect(w.get('[aria-live]').text()).toContain('Croissant')
  })

  it('reverts the sold-out toggle and shows the error when the API fails', async () => {
    vi.spyOn(api, 'send').mockRejectedValue(new ApiError(404, 'Produit introuvable'))
    const { w } = await mountList()
    const sw = w.get('button[role="switch"][aria-label*="Croissant"]')
    await sw.trigger('click')
    await flushPromises()
    expect(sw.attributes('aria-checked')).toBe('false')
    expect(w.get('[role="alert"]').text()).toContain('Produit introuvable')
  })

  it('moves a product down within its category and saves the order', async () => {
    const send = vi.spyOn(api, 'send').mockResolvedValue(null as never)
    const { w } = await mountList()
    await w.get('button[aria-label="Descendre Baguette"]').trigger('click')
    await flushPromises()
    expect(send).toHaveBeenCalledWith('PUT', '/admin/products/order', {
      category_id: 1,
      product_ids: [2, 1],
    })
    expect(w.findAll('tbody tr')[0].text()).toContain('Pain complet')
  })

  it('disables the first up and last down buttons', async () => {
    const { w } = await mountList()
    expect(
      w.get('button[aria-label="Monter Baguette"]').attributes('disabled'),
    ).toBeDefined()
    expect(
      w.get('button[aria-label="Descendre Pain complet"]').attributes('disabled'),
    ).toBeDefined()
  })

  it('restores the order when saving it fails', async () => {
    vi.spyOn(api, 'send').mockRejectedValue(
      new ApiError(0, 'Impossible de joindre le serveur.'),
    )
    const { w } = await mountList()
    await w.get('button[aria-label="Descendre Baguette"]').trigger('click')
    await flushPromises()
    expect(w.findAll('tbody tr')[0].text()).toContain('Baguette')
    expect(w.get('[role="alert"]').text()).toContain('Impossible de joindre')
  })

  it('asks before deleting and only deletes on confirmation', async () => {
    const send = vi.spyOn(api, 'send').mockResolvedValue(null as never)
    const { w } = await mountList()
    await w.get('button[aria-label="Supprimer Baguette"]').trigger('click')
    expect(w.get('dialog').text()).toContain('Baguette')
    expect(send).not.toHaveBeenCalled()
    await w.get('dialog button[data-cancel]').trigger('click')
    expect(send).not.toHaveBeenCalled()
    expect(w.text()).toContain('Baguette')

    await w.get('button[aria-label="Supprimer Baguette"]').trigger('click')
    await w.get('dialog button[data-confirm]').trigger('click')
    await flushPromises()
    expect(send).toHaveBeenCalledWith('DELETE', '/admin/products/1')
    expect(
      w
        .findAll('tbody tr')
        .map((r) => r.text())
        .join(),
    ).not.toContain('Baguette')
    expect(w.get('[aria-live]').text()).toContain('supprimé')
  })

  it('shows a retry when the list cannot load', async () => {
    vi.spyOn(api, 'get').mockRejectedValue(new ApiError(500, 'Erreur serveur'))
    const { w } = await mountList()
    expect(w.get('[role="alert"]').text()).toContain('Erreur serveur')
    expect(w.find('button.retry').exists()).toBe(true)
  })

  it('goes back to the login on a 401', async () => {
    vi.spyOn(api, 'send').mockRejectedValue(new ApiError(401, 'Non authentifié'))
    const { w, router } = await mountList()
    await w.get('button[role="switch"][aria-label*="Croissant"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.path).toBe('/admin/connexion')
    expect(router.currentRoute.value.query.redirect).toBe('/admin/produits')
  })
})
