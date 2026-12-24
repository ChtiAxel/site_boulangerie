// @vitest-environment jsdom
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { api } from '@/api/client'
import App from './App.vue'

const Page = { template: '<h1>Page</h1>' }

const wrappers: VueWrapper[] = []

async function mountAt(path: string) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:p(.*)*', component: Page }],
  })
  await router.push(path)
  await router.isReady()
  const w = mount(App, { global: { plugins: [router] }, attachTo: document.body })
  wrappers.push(w)
  await flushPromises()
  return { w, router }
}

describe('App layout', () => {
  afterEach(() => {
    wrappers.splice(0).forEach((w) => w.unmount())
    document.body.className = ''
  })
  beforeEach(() => {
    document.body.innerHTML = ''
    vi.spyOn(api, 'get').mockImplementation(async (path: string) => {
      if (path === '/credits') return ['Photo A', 'Photo B'] as never
      return {
        is_open: false,
        closes_at: null,
        next_opening: null,
        today: { date: '', slots: [], label: null },
      } as never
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

  it('Escape returns focus to the toggle', async () => {
    const { w } = await mountAt('/')
    const btn = w.find('button.menu-toggle')
    await btn.trigger('click')
    ;(w.find('nav a').element as HTMLElement).focus()
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await flushPromises()
    expect(document.activeElement).toBe(btn.element)
  })

  it('releases the scroll lock when the viewport widens past the breakpoint', async () => {
    let onChange: ((e: { matches: boolean }) => void) | undefined
    vi.stubGlobal('matchMedia', (q: string) => ({
      matches: true,
      media: q,
      addEventListener: (_: string, cb: typeof onChange) => (onChange = cb),
      removeEventListener: () => {},
    }))
    const { w } = await mountAt('/')
    const btn = w.find('button.menu-toggle')
    await btn.trigger('click')
    expect(document.body.classList.contains('menu-open')).toBe(true)
    onChange?.({ matches: false })
    await flushPromises()
    expect(btn.attributes('aria-expanded')).toBe('false')
    expect(document.body.classList.contains('menu-open')).toBe(false)
    vi.unstubAllGlobals()
  })

  it('shows the open status in the bar, outside the collapsible menu', async () => {
    const { w } = await mountAt('/')
    expect(w.find('.bar > .open-status').exists()).toBe(true)
    expect(w.find('.menu .open-status').exists()).toBe(false)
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
