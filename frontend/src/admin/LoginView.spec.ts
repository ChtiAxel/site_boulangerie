// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { ApiError, api } from '@/api/client'
import LoginView from './LoginView.vue'

async function mountAt(url: string) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/admin/connexion', component: LoginView },
      { path: '/:p(.*)*', component: { template: '<p>ailleurs</p>' } },
    ],
  })
  await router.push(url)
  await router.isReady()
  const w = mount(LoginView, { global: { plugins: [router] } })
  return { w, router }
}

async function fill(w: Awaited<ReturnType<typeof mountAt>>['w']) {
  await w.get('#login-email').setValue('boulanger@exemple.example')
  await w.get('#login-password').setValue('motdepasse')
  await w.get('form').trigger('submit')
}

describe('LoginView', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => vi.restoreAllMocks())

  it('has labelled fields', async () => {
    const { w } = await mountAt('/admin/connexion')
    expect(w.get('label[for="login-email"]').text()).toBe('Adresse e-mail')
    expect(w.get('label[for="login-password"]').text()).toBe('Mot de passe')
  })

  it('shows the API message in an alert on 401 and 429', async () => {
    const send = vi
      .spyOn(api, 'send')
      .mockRejectedValue(new ApiError(401, 'Identifiants incorrects'))
    const { w } = await mountAt('/admin/connexion')
    await fill(w)
    await flushPromises()
    expect(w.get('[role="alert"]').text()).toBe('Identifiants incorrects')
    send.mockRejectedValue(
      new ApiError(429, 'Trop de tentatives, réessayez dans 15 minutes'),
    )
    await w.get('form').trigger('submit')
    await flushPromises()
    expect(w.get('[role="alert"]').text()).toContain('Trop de tentatives')
  })

  it('disables the button while sending', async () => {
    let done!: () => void
    vi.spyOn(api, 'send').mockImplementation(
      () => new Promise<never>((r) => (done = () => r(null as never))),
    )
    vi.spyOn(api, 'get').mockResolvedValue({ email: 'a@b.example' } as never)
    const { w } = await mountAt('/admin/connexion')
    await fill(w)
    expect(w.get('button[type="submit"]').attributes('disabled')).toBeDefined()
    done()
    await flushPromises()
  })

  it('follows ?redirect= inside /admin only', async () => {
    vi.spyOn(api, 'send').mockResolvedValue(null as never)
    vi.spyOn(api, 'get').mockResolvedValue({ email: 'a@b.example' } as never)
    const ok = await mountAt('/admin/connexion?redirect=/admin/horaires')
    await fill(ok.w)
    await flushPromises()
    expect(ok.router.currentRoute.value.path).toBe('/admin/horaires')

    const bad = await mountAt('/admin/connexion?redirect=//evil.example')
    await fill(bad.w)
    await flushPromises()
    expect(bad.router.currentRoute.value.path).toBe('/admin/produits')
  })
})
