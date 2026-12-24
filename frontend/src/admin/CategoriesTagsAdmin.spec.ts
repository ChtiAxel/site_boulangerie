// @vitest-environment jsdom
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { ApiError, api } from '@/api/client'
import CategoriesTagsAdmin from './CategoriesTagsAdmin.vue'

const wrappers: VueWrapper[] = []
async function mountPage() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:p(.*)*', component: CategoriesTagsAdmin }],
  })
  await router.push('/admin/categories')
  await router.isReady()
  const w = mount(CategoriesTagsAdmin, {
    global: { plugins: [router] },
    attachTo: document.body,
  })
  wrappers.push(w)
  await flushPromises()
  return w
}

describe('CategoriesTagsAdmin', () => {
  beforeEach(() => {
    document.body.innerHTML = ''
    vi.spyOn(api, 'get').mockImplementation(async (path: string) => {
      if (path === '/admin/categories')
        return [
          { id: 1, slug: 'pains', name: 'Pains', position: 0 },
          { id: 2, slug: 'viennoiseries', name: 'Viennoiseries', position: 1 },
        ] as never
      if (path === '/admin/tags') return [{ id: 7, slug: 'bio', name: 'Bio' }] as never
      throw new Error(path)
    })
  })
  afterEach(() => {
    wrappers.splice(0).forEach((w) => w.unmount())
    vi.restoreAllMocks()
  })

  it('shows the 409 message when deleting a category in use, without crashing', async () => {
    const send = vi
      .spyOn(api, 'send')
      .mockRejectedValue(
        new ApiError(409, 'Cette catégorie contient encore des produits'),
      )
    const w = await mountPage()
    await w.get('[data-cat="1"] [data-delete]').trigger('click')
    await w.get('dialog [data-confirm]').trigger('click')
    await flushPromises()
    expect(send).toHaveBeenCalledWith('DELETE', '/admin/categories/1')
    expect(w.get('[role=alert]').text()).toContain('contient encore des produits')
    expect(w.find('[data-cat="1"]').exists()).toBe(true)
  })

  it('creates a tag and renames a category keeping its position', async () => {
    const send = vi
      .spyOn(api, 'send')
      .mockImplementation(async (m: string, p: string, b?: unknown) => {
        if (p === '/admin/tags')
          return { id: 8, slug: 'vegan', name: (b as { name: string }).name } as never
        return { id: 2, slug: 'viennoiseries', ...(b as object) } as never
      })
    const w = await mountPage()
    await w.get('#new-tag').setValue('Vegan')
    await w.get('[data-new-tag-form]').trigger('submit')
    await flushPromises()
    expect(send).toHaveBeenCalledWith('POST', '/admin/tags', { name: 'Vegan' })
    await w.get('[data-cat="2"] [data-rename]').trigger('click')
    await w.get('[data-cat="2"] input').setValue('Douceurs')
    await w.get('[data-cat="2"] form').trigger('submit')
    await flushPromises()
    expect(send).toHaveBeenCalledWith('PUT', '/admin/categories/2', {
      name: 'Douceurs',
      position: 1,
    })
  })

  it('moves a category down by renumbering positions', async () => {
    const send = vi.spyOn(api, 'send').mockResolvedValue({} as never)
    const w = await mountPage()
    await w.get('[data-cat="1"] [data-move="1"]').trigger('click')
    await flushPromises()
    expect(send).toHaveBeenCalledWith('PUT', '/admin/categories/2', {
      name: 'Viennoiseries',
      position: 0,
    })
    expect(send).toHaveBeenCalledWith('PUT', '/admin/categories/1', {
      name: 'Pains',
      position: 1,
    })
    expect(w.findAll('[data-cat]').map((e) => e.attributes('data-cat'))).toEqual([
      '2',
      '1',
    ])
  })
})
