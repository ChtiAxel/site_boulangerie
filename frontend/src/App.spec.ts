// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { api } from '@/api/client'
import App from './App.vue'

const Page = { template: '<h1>Page</h1>' }

async function mountAt(path: string) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:p(.*)*', component: Page }],
  })
  await router.push(path)
  await router.isReady()
  const w = mount(App, { global: { plugins: [router] }, attachTo: document.body })
  await flushPromises()
  return { w, router }
}

describe('App layout', () => {
  beforeEach(() => {
    document.body.innerHTML = ''
    vi.spyOn(api, 'get').mockImplementation(async (path: string) => {
      if (path === '/credits') return ['Photo A', 'Photo B'] as never
      return { is_open: false, closes_at: null, next_opening: null, today: { date: '', slots: [], label: null } } as never
    })
  })

  it('has skip link first, header, main and footer', async () => {
    const { w } = await mountAt('/')
    expect(w.find('a').text()).toBe('Aller au contenu')
    expect(w.find('header').exists()).toBe(true)
    expect(w.find('main#contenu').exists()).toBe(true)
    expect(w.find('footer').text()).toContain('Photos : Photo A · Photo B')
    expect(w.find('footer a[href="/admin/connexion"]').text()).toBe('Espace boulanger')
  })

  it('hides header and footer on admin routes', async () => {
    const { w } = await mountAt('/admin/produits')
    expect(w.find('header').exists()).toBe(false)
    expect(w.find('footer').exists()).toBe(false)
    expect(w.find('main#contenu').exists()).toBe(true)
  })

  it('menu toggles with aria-expanded and closes on Escape', async () => {
    const { w } = await mountAt('/')
    const btn = w.find('button.menu-toggle')
    expect(btn.attributes('aria-expanded')).toBe('false')
    expect(btn.attributes('aria-label')).toBeTruthy()
    await btn.trigger('click')
    expect(btn.attributes('aria-expanded')).toBe('true')
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await flushPromises()
    expect(btn.attributes('aria-expanded')).toBe('false')
  })

  it('menu closes on navigation', async () => {
    const { w, router } = await mountAt('/')
    const btn = w.find('button.menu-toggle')
    await btn.trigger('click')
    await router.push('/infos')
    await flushPromises()
    expect(btn.attributes('aria-expanded')).toBe('false')
  })
})
