// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { ApiError, api } from '@/api/client'
import type { Category, ProductSummary, Status } from '@/api/types'
import { product } from '@/test-fixtures'
import HomeView from './HomeView.vue'

const categories: Category[] = [
  { id: 1, slug: 'pains', name: 'Pains' },
  { id: 2, slug: 'viennoiseries', name: 'Viennoiseries' },
  { id: 3, slug: 'patisseries', name: 'Pâtisseries' },
  { id: 4, slug: 'sale', name: 'Salé' },
]

function status(slots: Status['today']['slots'], label: string | null = null): Status {
  return {
    is_open: true,
    closes_at: null,
    next_opening: null,
    today: { date: '2026-12-23', slots, label },
  }
}

const showcase: ProductSummary[] = [
  product({ id: 1, slug: 'eclair', name: 'Éclair', sold_out: true }),
  product({ id: 2, slug: 'croissant', name: 'Croissant', photo: null }),
  product({ id: 3, slug: 'baguette', name: 'Baguette' }),
]

function mockApi(over: Record<string, unknown> = {}) {
  const data: Record<string, unknown> = {
    '/showcase': showcase,
    '/categories': categories,
    '/status': status([
      { opens: '07:00', closes: '13:00' },
      { opens: '15:30', closes: '19:30' },
    ]),
    ...over,
  }
  vi.spyOn(api, 'get').mockImplementation(async (path: string) => {
    const v = data[path]
    if (v instanceof Error) throw v
    return v as never
  })
}

async function mountHome() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:p(.*)*', component: { template: '<div />' } }],
  })
  await router.push('/')
  const w = mount(HomeView, { global: { plugins: [router] } })
  await flushPromises()
  return w
}

describe('HomeView', () => {
  afterEach(() => vi.restoreAllMocks())

  it('has one h1 with the shop name and the showcase button', async () => {
    mockApi()
    const w = await mountHome()
    expect(w.findAll('h1')).toHaveLength(1)
    expect(w.find('h1').text()).toBe('Au Pain de Dunkerque')
    expect(w.text()).toContain('Boulangerie · Pâtisserie')
    expect(w.find('a[href="#vitrine"]').text()).toBe('Voir la vitrine du jour')
  })

  it('lists available tags before sold-out ones', async () => {
    mockApi()
    const w = await mountHome()
    const names = w.findAll('#vitrine .price-tag .name').map((n) => n.text())
    expect(names).toEqual(['Croissant', 'Baguette', 'Éclair'])
    expect(w.findAll('#vitrine .is-sold-out')).toHaveLength(1)
  })

  it('uses the first featured photo for the hero', async () => {
    mockApi()
    const w = await mountHome()
    expect(w.find('.devanture img').attributes('src')).toBe('/m/a-960.webp')
    expect(w.find('.devanture img').attributes('loading')).toBe('eager')
  })

  it("shows today's hours and the category links", async () => {
    mockApi()
    const w = await mountHome()
    expect(w.find('.today-hours').text()).toContain(
      'Aujourd’hui : 7h00 – 13h00 · 15h30 – 19h30',
    )
    const links = w.findAll('.categories a').map((a) => a.attributes('href'))
    expect(links).toEqual([
      '/produits?category=pains',
      '/produits?category=viennoiseries',
      '/produits?category=patisseries',
      '/produits?category=sale',
    ])
  })

  it('says closed today and shows the exception label', async () => {
    mockApi({ '/status': status([], 'Noël') })
    const w = await mountHome()
    expect(w.find('.today-hours').text()).toContain('Fermé aujourd’hui')
    expect(w.find('.today-hours').text()).toContain('Noël')
  })

  it('shows a busy loading message while the showcase loads', async () => {
    vi.spyOn(api, 'get').mockImplementation(() => new Promise(() => {}))
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: '/:p(.*)*', component: { template: '<div />' } }],
    })
    await router.push('/')
    const w = mount(HomeView, { global: { plugins: [router] } })
    await flushPromises()
    expect(w.find('#vitrine').attributes('aria-busy')).toBe('true')
    expect(w.find('#vitrine').text()).toContain('Chargement de la vitrine…')
  })

  it('shows a message when the showcase is empty or fails', async () => {
    mockApi({ '/showcase': [] })
    let w = await mountHome()
    expect(w.find('#vitrine').text()).toContain('Aucun produit en vitrine')
    vi.restoreAllMocks()
    mockApi({ '/showcase': new ApiError(0, 'x') })
    w = await mountHome()
    expect(w.find('#vitrine').text()).toContain('n’a pas pu être chargée')
  })

  it('reloads the showcase and today hours when the Paris date changes', async () => {
    vi.useFakeTimers()
    try {
      mockApi()
      const w = await mountHome()
      expect(w.text()).toContain('Mercredi 23 décembre')
      const calls = (path: string) =>
        vi.mocked(api.get).mock.calls.filter((c) => c[0] === path).length
      expect(calls('/showcase')).toBe(1)

      // same day: the poll asks for the status but does not reload the showcase
      await vi.advanceTimersByTimeAsync(60_000)
      expect(calls('/status')).toBe(2)
      expect(calls('/showcase')).toBe(1)

      // midnight passed: the next check sees a new date
      mockApi({
        '/status': {
          ...status([{ opens: '07:00', closes: '13:00' }]),
          today: {
            date: '2026-12-24',
            slots: [{ opens: '07:00', closes: '13:00' }],
            label: null,
          },
        },
      })
      await vi.advanceTimersByTimeAsync(60_000)
      await flushPromises()
      expect(calls('/showcase')).toBe(2)
      expect(w.text()).toContain('Jeudi 24 décembre')

      // unmounting stops the timer
      w.unmount()
      vi.mocked(api.get).mockClear()
      await vi.advanceTimersByTimeAsync(120_000)
      expect(api.get).not.toHaveBeenCalled()
    } finally {
      vi.useRealTimers()
    }
  })
})
