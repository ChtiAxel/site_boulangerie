// @vitest-environment jsdom
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { ApiError, api } from '@/api/client'
import type { HoursException } from '@/api/types'
import ExceptionsAdmin from './ExceptionsAdmin.vue'

const list: HoursException[] = [
  {
    id: 1,
    start_date: '2020-08-01',
    end_date: '2020-08-15',
    label: 'Vieilles vacances',
    closed: true,
    slots: [],
  },
  {
    id: 2,
    start_date: '2999-12-24',
    end_date: '2999-12-24',
    label: 'Réveillon',
    closed: false,
    slots: [{ opens: '07:00', closes: '15:00' }],
  },
]

const wrappers: VueWrapper[] = []
async function mountPage() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:p(.*)*', component: ExceptionsAdmin }],
  })
  await router.push('/admin/exceptions')
  await router.isReady()
  const w = mount(ExceptionsAdmin, {
    global: { plugins: [router] },
    attachTo: document.body,
  })
  wrappers.push(w)
  await flushPromises()
  return w
}

async function fillClosed(w: VueWrapper) {
  await w.get('#exc-start').setValue('2999-05-01')
  await w.get('#exc-label').setValue('Fête du travail')
  await w.get('#exc-closed').setValue(true)
}

describe('ExceptionsAdmin', () => {
  beforeEach(() => {
    document.body.innerHTML = ''
    vi.spyOn(api, 'get').mockResolvedValue(structuredClone(list) as never)
  })
  afterEach(() => {
    wrappers.splice(0).forEach((w) => w.unmount())
    vi.restoreAllMocks()
  })

  it('lists upcoming exceptions, past ones inside a collapsed block', async () => {
    const w = await mountPage()
    expect(w.get('[data-upcoming]').text()).toContain('Réveillon')
    const past = w.get('details[data-past]')
    expect(past.attributes('open')).toBeUndefined()
    expect(past.text()).toContain('Vieilles vacances')
  })

  it('creates a closed exception with closed true and no slots; end defaults to start', async () => {
    const send = vi.spyOn(api, 'send').mockResolvedValue({ ...list[0], id: 3 } as never)
    const w = await mountPage()
    await fillClosed(w)
    expect((w.get('#exc-end').element as HTMLInputElement).value).toBe('2999-05-01')
    await w.get('form').trigger('submit')
    await flushPromises()
    expect(send).toHaveBeenCalledWith('POST', '/admin/exceptions', {
      start_date: '2999-05-01',
      end_date: '2999-05-01',
      label: 'Fête du travail',
      closed: true,
      slots: [],
    })
  })

  it('creates an exception with special slots', async () => {
    const send = vi.spyOn(api, 'send').mockResolvedValue(list[1] as never)
    const w = await mountPage()
    await w.get('#exc-start').setValue('2999-05-08')
    await w.get('#exc-label').setValue('Pont')
    const times = w.findAll('form input[type=time]')
    await times[0].setValue('08:00')
    await times[1].setValue('12:00')
    await w.get('form').trigger('submit')
    await flushPromises()
    const body = send.mock.calls[0][2] as { closed: boolean; slots: unknown[] }
    expect(body.closed).toBe(false)
    expect(body.slots).toEqual([{ opens: '08:00', closes: '12:00' }])
  })

  it('shows the 409 overlap message in an alert next to the form', async () => {
    vi.spyOn(api, 'send').mockRejectedValue(
      new ApiError(409, 'Cette période chevauche une exception existante'),
    )
    const w = await mountPage()
    await fillClosed(w)
    await w.get('form').trigger('submit')
    await flushPromises()
    expect(w.get('[data-form-alert]').attributes('role')).toBe('alert')
    expect(w.get('[data-form-alert]').text()).toBe(
      'Cette période chevauche une exception existante',
    )
  })

  it('edits with PUT and deletes after confirmation', async () => {
    const send = vi.spyOn(api, 'send').mockResolvedValue(list[1] as never)
    const w = await mountPage()
    await w.get('[data-upcoming] [data-edit]').trigger('click')
    expect((w.get('#exc-label').element as HTMLInputElement).value).toBe('Réveillon')
    await w.get('form').trigger('submit')
    await flushPromises()
    expect(send.mock.calls[0].slice(0, 2)).toEqual(['PUT', '/admin/exceptions/2'])
    await w.get('[data-upcoming] [data-delete]').trigger('click')
    await w.get('dialog [data-confirm]').trigger('click')
    await flushPromises()
    expect(send).toHaveBeenLastCalledWith('DELETE', '/admin/exceptions/2')
  })

  it('refuses to send a slot that closes before it opens', async () => {
    const send = vi.spyOn(api, 'send')
    const w = await mountPage()
    await w.get('#exc-start').setValue('2999-05-08')
    await w.get('#exc-label').setValue('Pont')
    const times = w.findAll('form input[type=time]')
    await times[0].setValue('14:00')
    await times[1].setValue('12:00')
    await w.get('form').trigger('submit')
    expect(send).not.toHaveBeenCalled()
    expect(w.get('[data-form-alert]').text()).toContain('doit précéder')
  })
})
