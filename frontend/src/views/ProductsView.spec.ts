// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'
import { ApiError, api } from '@/api/client'
import type { Allergen, Category, ProductSummary, Tag } from '@/api/types'
import { product } from '@/test-fixtures'
import ProductsView from './ProductsView.vue'

const categories: Category[] = [
  { id: 1, slug: 'pains', name: 'Pains' },
  { id: 2, slug: 'viennoiseries', name: 'Viennoiseries' },
]
const tags: Tag[] = [
  { slug: 'bio', name: 'Bio' },
  { slug: 'nouveau', name: 'Nouveau' },
]
const allergens: Allergen[] = [
  { code: 'gluten', name: 'Gluten' },
  { code: 'lait', name: 'Lait' },
]

const items: ProductSummary[] = [
  product({ id: 1, slug: 'baguette', name: 'Baguette', allergens: [allergens[0]] }),
  product({
    id: 2,
    slug: 'croissant',
    name: 'Croissant',
    category: { slug: 'viennoiseries', name: 'Viennoiseries' },
    sold_out: true,
  }),
  product({ id: 3, slug: 'pain-complet', name: 'Pain complet' }),
]

function mockApi(products: ProductSummary[] | Error = items) {
  return vi.spyOn(api, 'get').mockImplementation(async (path: string) => {
    if (path === '/categories') return categories as never
    if (path === '/tags') return tags as never
    if (path === '/allergens') return allergens as never
    if (path === '/products') {
      if (products instanceof Error) throw products
      return products as never
    }
    throw new Error(path)
  })
}

async function mountAt(url: string) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:p(.*)*', component: ProductsView }],
  })
  await router.push(url)
  await router.isReady()
  const w = mount(ProductsView, { global: { plugins: [router] } })
  await flushPromises()
  return { w, router }
}

const asList = (v: unknown) => (Array.isArray(v) ? v : [v])

describe('ProductsView', () => {
  afterEach(() => vi.restoreAllMocks())

  it('has one h1 and groups products under category headings', async () => {
    mockApi()
    const { w } = await mountAt('/produits')
    expect(w.findAll('h1')).toHaveLength(1)
    const heads = w.findAll('.group h2').map((h) => h.text())
    expect(heads).toEqual(['Pains', 'Viennoiseries'])
    expect(w.findAll('.group')[0].findAll('.price-tag')).toHaveLength(2)
    expect(w.findAll('.is-sold-out')).toHaveLength(1)
  })

  it('announces the count in a polite live region', async () => {
    mockApi()
    const { w } = await mountAt('/produits')
    const live = w.find('[aria-live="polite"]')
    expect(live.text()).toBe('3 produits')
  })

  it('toggling « Sans gluten » calls the API and updates the URL', async () => {
    const get = mockApi()
    const { w, router } = await mountAt('/produits')
    const btn = w.findAll('button').find((b) => b.text() === 'Sans gluten')!
    expect(btn.attributes('aria-pressed')).toBe('false')
    await btn.trigger('click')
    await flushPromises()
    expect(asList(router.currentRoute.value.query.without)).toEqual(['gluten'])
    const last = get.mock.calls.filter((c) => c[0] === '/products').at(-1)!
    expect(last[1]).toEqual({ without: ['gluten'] })
    expect(btn.attributes('aria-pressed')).toBe('true')
    await btn.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query.without).toBeUndefined()
  })

  it('pre-selects tags and category from the URL', async () => {
    const get = mockApi()
    const { w } = await mountAt('/produits?tag=bio&tag=nouveau&category=pains')
    const pressed = w
      .findAll('button[aria-pressed="true"]')
      .map((b) => b.text())
      .sort()
    expect(pressed).toEqual(['Bio', 'Nouveau', 'Pains'])
    expect(get).toHaveBeenCalledWith('/products', {
      category: 'pains',
      tag: ['bio', 'nouveau'],
    })
  })

  it('refetches when the URL changes (back button)', async () => {
    const get = mockApi()
    const { router } = await mountAt('/produits')
    await router.replace('/produits?tag=bio')
    await flushPromises()
    expect(get).toHaveBeenLastCalledWith('/products', { tag: ['bio'] })
  })

  it('empty result shows a message and a reset button', async () => {
    mockApi([])
    const { w, router } = await mountAt('/produits?tag=bio')
    expect(w.text()).toContain('Aucun produit ne correspond à ces filtres')
    expect(w.find('[aria-live="polite"]').text()).toBe('Aucun produit')
    const reset = w.findAll('button').find((b) => b.text() === 'Effacer les filtres')!
    await reset.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({})
  })

  it('shows a French error with a retry button', async () => {
    mockApi(new ApiError(0, 'x'))
    const { w } = await mountAt('/produits')
    expect(w.text()).toContain('Les produits n’ont pas pu être chargés')
    expect(w.findAll('button').some((b) => b.text() === 'Réessayer')).toBe(true)
  })

  it('shows allergens on the cards', async () => {
    mockApi()
    const { w } = await mountAt('/produits')
    expect(w.find('.allergens').text()).toContain('Gluten')
  })

  it('recovers from an unknown filter (422) with a reset button', async () => {
    mockApi(new ApiError(422, 'Étiquette inconnue'))
    const { w, router } = await mountAt('/produits?tag=disparu')
    expect(w.text()).toContain('Ce filtre n’existe plus.')
    expect(w.text()).not.toContain('Réessayer')
    const btn = w.findAll('button').find((b) => b.text() === 'Effacer les filtres')
    expect(btn).toBeTruthy()
    mockApi()
    await btn!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe('/produits')
  })

  it('offers to clear filters on a network error too, and retry reloads references', async () => {
    const spy = mockApi(new ApiError(0, 'x'))
    const { w } = await mountAt('/produits?tag=bio')
    const labels = w.findAll('button').map((b) => b.text())
    expect(labels).toContain('Réessayer')
    expect(labels).toContain('Effacer les filtres')
    spy.mockClear()
    await w
      .findAll('button')
      .find((b) => b.text() === 'Réessayer')!
      .trigger('click')
    await flushPromises()
    expect(spy).toHaveBeenCalledWith('/categories')
  })

  it('sets its title and does not refetch when leaving for a product', async () => {
    const spy = mockApi()
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/produits', component: ProductsView },
        { path: '/produits/:slug', component: { render: () => h('i') } },
      ],
    })
    await router.push('/produits')
    await router.isReady()
    // Mounted outside RouterView: it stays alive, as it does while the route changes on leave.
    mount(ProductsView, { global: { plugins: [router] } })
    await flushPromises()
    expect(document.title).toBe('Nos produits — Au Pain de Dunkerque')
    const calls = () => spy.mock.calls.filter(([p]) => p === '/products').length
    expect(calls()).toBe(1)
    await router.push('/produits/baguette')
    await flushPromises()
    expect(calls()).toBe(1)
  })
})
