// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { ApiError, api } from '@/api/client'
import AdminLayout from './AdminLayout.vue'

async function mountLayout() {
  const pinia = createPinia()
  setActivePinia(pinia)
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/admin/connexion', component: { template: '<p>connexion</p>' } },
      { path: '/admin/produits', component: { template: '<p>produits</p>' } },
    ],
  })
  await router.push('/admin/produits')
  await router.isReady()
  const w = mount(AdminLayout, { global: { plugins: [router, pinia] } })
  return { w, router }
}

describe('AdminLayout logout', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('goes to the login after a successful logout', async () => {
    vi.spyOn(api, 'send').mockResolvedValue(null as never)
    const { w, router } = await mountLayout()
    await w
      .findAll('button')
      .find((b) => b.text() === 'Se déconnecter')!
      .trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.path).toBe('/admin/connexion')
  })

  it('stays and shows an error when the logout call fails', async () => {
    vi.spyOn(api, 'send').mockRejectedValue(new ApiError(0, 'réseau'))
    const { w, router } = await mountLayout()
    await w
      .findAll('button')
      .find((b) => b.text() === 'Se déconnecter')!
      .trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.path).toBe('/admin/produits')
    expect(w.get('[role=alert]').text()).toContain('déconnexion a échoué')
  })
})
