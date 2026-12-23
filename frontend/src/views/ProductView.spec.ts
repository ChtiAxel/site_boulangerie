// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'
import { ApiError, api } from '@/api/client'
import type { ProductDetail } from '@/api/types'
import { product } from '@/test-fixtures'
import ProductView from './ProductView.vue'

function detail(over: Partial<ProductDetail> = {}): ProductDetail {
  return {
    ...product({
      slug: 'croissant',
      name: 'Croissant pur beurre',
      price_cents: 130,
      portion: '70 g',
      allergens: [
        { code: 'gluten', name: 'Gluten' },
        { code: 'lait', name: 'Lait' },
      ],
      tags: [{ slug: 'bio', name: 'Bio' }],
    }),
    description: 'Feuilleté, doré, fondant.',
    ingredients: 'Farine de blé, beurre, lait, sel.',
    ...over,
  }
}

async function mountAt(result: ProductDetail | Error) {
  const spy = vi.spyOn(api, 'get').mockImplementation(async () => {
    if (result instanceof Error) throw result
    return result as never
  })
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/produits', component: { template: '<i/>' } },
      { path: '/produits/:slug', component: ProductView },
    ],
  })
  await router.push('/produits/croissant')
  await router.isReady()
  const w = mount(ProductView, { global: { plugins: [router] } })
  await flushPromises()
  return { w, spy }
}

afterEach(() => vi.restoreAllMocks())

describe('ProductView', () => {
  it('shows the product with gluten and lait', async () => {
    const { w, spy } = await mountAt(detail())
    expect(spy).toHaveBeenCalledWith('/products/croissant')
    expect(w.findAll('h1')).toHaveLength(1)
    expect(w.get('h1').text()).toBe('Croissant pur beurre')
    expect(w.text()).toContain('1,30 €')
    expect(w.text()).toContain('70 g')
    expect(w.text()).toContain('Feuilleté, doré, fondant.')
    expect(w.text()).toContain('Ingrédients')
    expect(w.text()).toContain('Farine de blé, beurre, lait, sel.')
    expect(w.text()).toContain('Allergènes')
    expect(w.text()).toContain('Gluten')
    expect(w.text()).toContain('Lait')
    expect(w.text()).not.toContain('Arachides')
    expect(w.text()).toContain('Bio')
    expect(w.text()).toContain('Disponible aujourd’hui')
    expect(w.get('img').attributes('alt')).toContain('Croissant pur beurre')
    expect(document.title).toBe('Croissant pur beurre — Au Pain de Dunkerque')
  })

  it('does not leave a dangling comma in the alt when the portion is empty', async () => {
    const { w } = await mountAt(detail({ portion: '' }))
    expect(w.get('img').attributes('alt')).toBe('Croissant pur beurre')
  })

  it('says so when no allergen applies', async () => {
    const { w } = await mountAt(detail({ allergens: [] }))
    expect(w.text()).toContain('Aucun allergène réglementaire')
  })

  it('says sold out in words and strikes the price', async () => {
    const { w } = await mountAt(detail({ sold_out: true }))
    expect(w.text()).toContain('Épuisé aujourd’hui — revenez demain')
    expect(w.text()).not.toContain('Disponible aujourd’hui')
    expect(w.find('.price.is-struck').exists()).toBe(true)
  })

  it('shows a product-not-found page on 404', async () => {
    const { w } = await mountAt(new ApiError(404, 'Produit introuvable'))
    expect(w.get('h1').text()).toBe('Produit introuvable')
    const back = w.get('a[href="/produits"]')
    expect(back.text()).toContain('catalogue')
    expect(document.title).toBe('Produit introuvable — Au Pain de Dunkerque')
  })

  it('shows a French error with retry on other failures', async () => {
    const { w } = await mountAt(new ApiError(0, 'x'))
    expect(w.text()).toContain('n’a pas pu être chargé')
    expect(w.find('button').text()).toContain('Réessayer')
  })

  it('does not refetch nor retitle when leaving for the catalogue', async () => {
    const pending: ((v: ProductDetail) => void)[] = []
    const spy = vi
      .spyOn(api, 'get')
      .mockImplementation(
        () =>
          new Promise((resolve) => pending.push(resolve as (v: ProductDetail) => void)),
      )
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/produits', component: { render: () => h('i') } },
        { path: '/produits/:slug', component: ProductView },
      ],
    })
    await router.push('/produits/baguette-tradition')
    await router.isReady()
    // Mounted outside RouterView: the view sees the route change before it is unmounted.
    const w = mount(ProductView, { global: { plugins: [router] } })
    await flushPromises()
    expect(spy).toHaveBeenCalledTimes(1)
    await router.push('/produits')
    await flushPromises()
    expect(spy).toHaveBeenCalledTimes(1)
    document.title = 'Nos produits — Au Pain de Dunkerque'
    w.unmount()
    pending[0](detail())
    await flushPromises()
    expect(document.title).toBe('Nos produits — Au Pain de Dunkerque')
  })
})
