// @vitest-environment jsdom
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import type { ProductSummary } from '@/api/types'
import { product } from '@/test-fixtures'
import PriceTag from './PriceTag.vue'

function mountTag(p: ProductSummary) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:p(.*)*', component: { template: '<div />' } }],
  })
  return mount(PriceTag, { props: { product: p }, global: { plugins: [router] } })
}

describe('PriceTag', () => {
  it('shows euros big, cents small, the name and links to the product', () => {
    const w = mountTag(product())
    expect(w.find('.euros').text()).toBe('1')
    expect(w.find('.cents').text()).toBe(',30 €')
    expect(w.find('.name').text()).toBe('Baguette tradition')
    expect(w.find('a').attributes('href')).toBe('/produits/baguette-tradition')
    expect(w.classes()).not.toContain('is-sold-out')
    expect(w.text()).not.toContain('épuisé')
  })

  it('renders the photo with a srcset, lazily', () => {
    const img = mountTag(product()).find('img')
    expect(img.attributes('srcset')).toBe(
      '/m/a-480.webp 480w, /m/a-960.webp 960w, /m/a-1600.webp 1600w',
    )
    expect(img.attributes('loading')).toBe('lazy')
    // decorative: the visible name already labels the link
    expect(img.attributes('alt')).toBe('')
  })

  it('names the product once in the link text', () => {
    const w = mountTag(product())
    const imgAlt = w.find('img').attributes('alt') ?? ''
    const name = 'Baguette tradition'
    expect(`${imgAlt} ${w.text()}`.split(name).length - 1).toBe(1)
  })

  it('marks a sold-out product', () => {
    const w = mountTag(product({ sold_out: true }))
    expect(w.classes()).toContain('is-sold-out')
    expect(w.find('.visually-hidden').text()).toContain('épuisé')
  })

  it('works without a photo', () => {
    const w = mountTag(product({ photo: null }))
    expect(w.find('img').exists()).toBe(false)
    expect(w.find('.euros').text()).toBe('1')
  })
})
