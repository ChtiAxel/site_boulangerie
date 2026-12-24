// @vitest-environment jsdom
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { ApiError, api } from '@/api/client'
import type { ProductAdmin } from '@/api/types'
import { product } from '@/test-fixtures'
import ProductForm from './ProductForm.vue'

const allergens = [
  'gluten',
  'crustaces',
  'oeufs',
  'poisson',
  'arachides',
  'soja',
  'lait',
  'fruits-a-coque',
  'celeri',
  'moutarde',
  'sesame',
  'sulfites',
  'lupin',
  'mollusques',
].map((code) => ({ code, name: code }))

function admin(over: Partial<ProductAdmin> = {}): ProductAdmin {
  return {
    ...product({ id: 7, name: 'Baguette', price_cents: 130, allergens: [allergens[0]] }),
    description: 'Croustillante',
    ingredients: 'Farine',
    published: true,
    position: 0,
    category_id: 1,
    tag_ids: [2],
    ...over,
  }
}

const wrappers: VueWrapper[] = []

async function mountForm(path: string) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/admin/produits', component: { template: '<p>liste</p>' } },
      { path: '/admin/produits/:id', component: ProductForm },
    ],
  })
  await router.push(path)
  await router.isReady()
  const w = mount(ProductForm, { global: { plugins: [router] }, attachTo: document.body })
  wrappers.push(w)
  await flushPromises()
  return { w, router }
}

function pickFile(w: VueWrapper, file: File) {
  const input = w.get('input[type="file"]')
  Object.defineProperty(input.element, 'files', { value: [file], configurable: true })
  return input.trigger('change')
}

describe('ProductForm', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    document.body.innerHTML = ''
    URL.createObjectURL = vi.fn(() => 'blob:preview')
    URL.revokeObjectURL = vi.fn()
    vi.spyOn(api, 'get').mockImplementation(async (path: string) => {
      if (path === '/admin/categories')
        return [{ id: 1, slug: 'pains', name: 'Pains', position: 0 }] as never
      if (path === '/admin/tags')
        return [
          { id: 2, slug: 'bio', name: 'Bio' },
          { id: 3, slug: 'nouveau', name: 'Nouveau' },
        ] as never
      if (path === '/allergens') return allergens as never
      if (path === '/admin/products') return [admin()] as never
      throw new Error(path)
    })
  })
  afterEach(() => {
    wrappers.splice(0).forEach((w) => w.unmount())
    vi.restoreAllMocks()
  })

  it('offers the 14 allergens as checkboxes', async () => {
    const { w } = await mountForm('/admin/produits/nouveau')
    expect(w.findAll('fieldset.allergens input[type="checkbox"]')).toHaveLength(14)
  })

  it('shows « Image trop lourde (5 Mo maximum) » when the API answers 413', async () => {
    vi.spyOn(api, 'send').mockResolvedValue(admin() as never)
    vi.spyOn(api, 'upload').mockRejectedValue(
      new ApiError(413, 'Image trop lourde (5 Mo maximum)'),
    )
    const { w, router } = await mountForm('/admin/produits/nouveau')
    await w.get('#name').setValue('Baguette')
    await w.get('#price').setValue('1,30')
    await w.get('#category').setValue('1')
    await pickFile(w, new File(['x'], 'big.jpg', { type: 'image/jpeg' }))
    await w.get('form').trigger('submit')
    await flushPromises()
    const err = w.get('#photo-error')
    expect(err.text()).toContain('Image trop lourde (5 Mo maximum)')
    expect(w.get('input[type="file"]').attributes('aria-describedby')).toContain(
      'photo-error',
    )
    expect(router.currentRoute.value.path).not.toBe('/admin/produits') // stays to retry
  })

  it('creates a product with the typed values then returns to the list', async () => {
    const send = vi.spyOn(api, 'send').mockResolvedValue(admin() as never)
    const { w, router } = await mountForm('/admin/produits/nouveau')
    await w.get('#name').setValue('  Baguette ')
    await w.get('#price').setValue('1,30')
    await w.get('#portion').setValue('250 g')
    await w.get('#category').setValue('1')
    await w.get('input[name="tag-3"]').setValue(true)
    await w.get('input[name="allergen-lait"]').setValue(true)
    await w.get('form').trigger('submit')
    await flushPromises()
    expect(send).toHaveBeenCalledWith('POST', '/admin/products', {
      name: 'Baguette',
      description: '',
      price_cents: 130,
      portion: '250 g',
      ingredients: '',
      category_id: 1,
      tag_ids: [3],
      allergen_codes: ['lait'],
      featured: false,
      published: true,
    })
    expect(router.currentRoute.value.path).toBe('/admin/produits')
  })

  it('refuses an invalid price without calling the API', async () => {
    const send = vi.spyOn(api, 'send')
    const { w } = await mountForm('/admin/produits/nouveau')
    await w.get('#name').setValue('Baguette')
    await w.get('#price').setValue('0')
    await w.get('form').trigger('submit')
    await flushPromises()
    expect(send).not.toHaveBeenCalled()
    expect(w.get('#price-error').text()).toContain('prix')
    expect(w.get('#price').attributes('aria-invalid')).toBe('true')
  })

  it('loads an existing product and updates it with PUT', async () => {
    const send = vi
      .spyOn(api, 'send')
      .mockResolvedValue(admin({ price_cents: 150 }) as never)
    const { w } = await mountForm('/admin/produits/7')
    expect((w.get('#name').element as HTMLInputElement).value).toBe('Baguette')
    expect((w.get('#price').element as HTMLInputElement).value).toBe('1,30')
    expect(
      (w.get('input[name="allergen-gluten"]').element as HTMLInputElement).checked,
    ).toBe(true)
    expect((w.get('input[name="tag-2"]').element as HTMLInputElement).checked).toBe(true)
    await w.get('#price').setValue('1,50')
    await w.get('form').trigger('submit')
    await flushPromises()
    expect(send).toHaveBeenCalledWith(
      'PUT',
      '/admin/products/7',
      expect.objectContaining({
        price_cents: 150,
        allergen_codes: ['gluten'],
        tag_ids: [2],
      }),
    )
  })

  it('shows the API detail on a 409 or 422', async () => {
    vi.spyOn(api, 'send').mockRejectedValue(
      new ApiError(409, 'Un produit porte déjà ce nom'),
    )
    const { w } = await mountForm('/admin/produits/nouveau')
    await w.get('#name').setValue('Baguette')
    await w.get('#price').setValue('1,30')
    await w.get('#category').setValue('1')
    await w.get('form').trigger('submit')
    await flushPromises()
    expect(w.get('[role="alert"]').text()).toContain('Un produit porte déjà ce nom')
  })

  it('previews the chosen photo and revokes the object URL on unmount', async () => {
    const { w } = await mountForm('/admin/produits/nouveau')
    expect(w.get('input[type="file"]').attributes('accept')).toBe(
      'image/jpeg,image/png,image/webp',
    )
    await pickFile(w, new File(['x'], 'a.jpg', { type: 'image/jpeg' }))
    expect(w.get('img.preview').attributes('src')).toBe('blob:preview')
    w.unmount()
    expect(URL.revokeObjectURL).toHaveBeenCalledWith('blob:preview')
  })

  it('disables the credit until a photo is picked, with a hint', async () => {
    const { w } = await mountForm('/admin/produits/7')
    const credit = w.get('#credit')
    expect(credit.attributes('disabled')).toBeDefined()
    expect(w.get('#credit-hint').text()).toBe(
      'Le crédit s’enregistre avec une nouvelle photo.',
    )
    await pickFile(w, new File(['x'], 'a.jpg', { type: 'image/jpeg' }))
    expect(w.get('#credit').attributes('disabled')).toBeUndefined()
  })

  it('moves to the edit URL after a successful creation when the photo upload fails', async () => {
    vi.spyOn(api, 'send').mockResolvedValue(admin({ id: 9 }) as never)
    vi.spyOn(api, 'upload').mockRejectedValue(
      new ApiError(415, 'Format non pris en charge'),
    )
    const { w, router } = await mountForm('/admin/produits/nouveau')
    await w.get('#name').setValue('Baguette')
    await w.get('#price').setValue('1,30')
    await pickFile(w, new File(['x'], 'a.jpg', { type: 'image/jpeg' }))
    await w.get('form').trigger('submit')
    await flushPromises()
    expect(router.currentRoute.value.path).toBe('/admin/produits/9')
    expect(w.get('[role=status]').text()).toContain('photo')
  })
})
