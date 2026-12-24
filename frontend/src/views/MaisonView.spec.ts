// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { ApiError, api } from '@/api/client'
import type { ProductSummary } from '@/api/types'
import { product } from '@/test-fixtures'
import MaisonView from './MaisonView.vue'

function photo(name: string) {
  return {
    s480: `/m/${name}-480.webp`,
    s960: `/m/${name}-960.webp`,
    s1600: `/m/${name}-1600.webp`,
    credit: null,
  }
}
const list: ProductSummary[] = [
  'baguette-tradition',
  'pain-de-seigle',
  'pain-aux-raisins',
  'brioche-nanterre',
  'tarte-aux-pommes',
].map((slug, i) =>
  product({
    id: i + 1,
    slug,
    name: slug,
    photo: photo(slug),
    featured: slug === 'baguette-tradition',
  }),
)

async function mountMaison(result: ProductSummary[] | Error) {
  vi.spyOn(api, 'get').mockImplementation(async () => {
    if (result instanceof Error) throw result
    return result as never
  })
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:p(.*)*', component: { template: '<i />' } }],
  })
  const w = mount(MaisonView, { global: { plugins: [router] } })
  await flushPromises()
  return w
}

afterEach(() => vi.restoreAllMocks())

describe('MaisonView', () => {
  it('has one h1, its title, and four different photos, none the home hero', async () => {
    const w = await mountMaison(list)
    expect(w.findAll('h1')).toHaveLength(1)
    expect(document.title).toBe('La maison — Au Pain de Dunkerque')
    const srcs = w.findAll('img').map((i) => i.attributes('src'))
    expect(srcs).toHaveLength(4)
    expect(new Set(srcs).size).toBe(4)
    expect(srcs).not.toContain('/m/baguette-tradition-960.webp')
    expect(srcs[0]).toBe('/m/pain-de-seigle-960.webp')
    expect(w.findAll('img').every((i) => i.attributes('alt'))).toBe(true)
  })

  it('stands in other photos when a preferred one is missing', async () => {
    const w = await mountMaison([
      ...list.filter((p) => p.slug !== 'brioche-nanterre'),
      product({ id: 9, slug: 'flan', name: 'Flan', photo: photo('flan') }),
    ])
    const srcs = w.findAll('img').map((i) => i.attributes('src'))
    expect(srcs).toContain('/m/flan-960.webp')
    expect(new Set(srcs).size).toBe(4)
  })

  it('keeps the text without empty frames when the photos fail', async () => {
    const w = await mountMaison(new ApiError(0, 'x'))
    expect(w.text()).toContain('Le pain d’abord')
    expect(w.find('.gold-frame').exists()).toBe(false)
  })
})
