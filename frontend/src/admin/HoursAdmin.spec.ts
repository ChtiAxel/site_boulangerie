// @vitest-environment jsdom
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { RouterView, createMemoryHistory, createRouter } from 'vue-router'
import { api } from '@/api/client'
import type { Hours } from '@/api/types'
import HoursAdmin from './HoursAdmin.vue'

const hours: Hours = {
  weekly: [
    { weekday: 0, slots: [] },
    { weekday: 1, slots: [{ opens: '07:00', closes: '19:00' }] },
    {
      weekday: 2,
      slots: [
        { opens: '07:00', closes: '12:30' },
        { opens: '15:00', closes: '19:00' },
      ],
    },
    { weekday: 3, slots: [{ opens: '07:00', closes: '19:00' }] },
    { weekday: 4, slots: [{ opens: '07:00', closes: '19:00' }] },
    { weekday: 5, slots: [{ opens: '07:00', closes: '19:00' }] },
    { weekday: 6, slots: [{ opens: '07:00', closes: '13:00' }] },
  ],
  exceptions: [],
}

const wrappers: VueWrapper[] = []
async function mountPage() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/admin/horaires', component: HoursAdmin },
      { path: '/ailleurs', component: { template: '<p>ailleurs</p>' } },
    ],
  })
  await router.push('/admin/horaires')
  await router.isReady()
  const w = mount(RouterView, { global: { plugins: [router] }, attachTo: document.body })
  wrappers.push(w)
  await flushPromises()
  return { w, router }
}

describe('HoursAdmin', () => {
  beforeEach(() => {
    document.body.innerHTML = ''
    vi.spyOn(api, 'get').mockResolvedValue(structuredClone(hours) as never)
  })
  afterEach(() => {
    wrappers.splice(0).forEach((w) => w.unmount())
    vi.restoreAllMocks()
  })

  it('shows 7 rows Monday to Sunday, Monday closed', async () => {
    const { w } = await mountPage()
    const rows = w.findAll('[data-day]')
    expect(rows).toHaveLength(7)
    expect(rows[0].text()).toContain('Lundi')
    expect(rows[6].text()).toContain('Dimanche')
    expect(
      (rows[0].get('input[type=checkbox]').element as HTMLInputElement).checked,
    ).toBe(true)
    expect(rows[2].findAll('input[type=time]')).toHaveLength(4)
  })

  it('saves the whole week in one call, Monday with no slots', async () => {
    const send = vi.spyOn(api, 'send').mockResolvedValue(hours as never)
    const { w } = await mountPage()
    await w.get('[data-day="3"] input[type=time]').setValue('08:00')
    await w.get('form').trigger('submit')
    await flushPromises()
    expect(send).toHaveBeenCalledTimes(1)
    const [method, path, body] = send.mock.calls[0] as [
      string,
      string,
      { weekday: number; slots: unknown[] }[],
    ]
    expect([method, path]).toEqual(['PUT', '/admin/hours/weekly'])
    expect(body).toHaveLength(7)
    expect(body[0]).toEqual({ weekday: 0, slots: [] })
    expect(body[3].slots).toEqual([{ opens: '08:00', closes: '19:00' }])
    expect(w.get('[role=status]').text()).toContain('Horaires enregistrés')
  })

  it('blocks a slot whose start is not before its end', async () => {
    const send = vi.spyOn(api, 'send')
    const { w } = await mountPage()
    await w.get('[data-day="1"] input[type=time]').setValue('20:00')
    expect(w.get('[data-day="1"]').text()).toContain('doit précéder')
    await w.get('form').trigger('submit')
    expect(send).not.toHaveBeenCalled()
  })

  it('blocks two overlapping slots', async () => {
    const { w } = await mountPage()
    await w.findAll('[data-day="2"] input[type=time]')[2].setValue('12:00')
    expect(w.get('[data-day="2"]').text()).toContain('se chevauchent')
  })

  it('adds and removes a slot, at most two', async () => {
    const { w } = await mountPage()
    const day = () => w.get('[data-day="1"]')
    await day().get('[data-add]').trigger('click')
    expect(day().findAll('input[type=time]')).toHaveLength(4)
    expect(day().find('[data-add]').exists()).toBe(false)
    await day().findAll('[data-remove]')[1].trigger('click')
    expect(day().findAll('input[type=time]')).toHaveLength(2)
  })

  it('shows the API detail when saving fails', async () => {
    const { ApiError } = await import('@/api/client')
    vi.spyOn(api, 'send').mockRejectedValue(
      new ApiError(422, 'Les 7 jours doivent être renseignés'),
    )
    const { w } = await mountPage()
    await w.get('[data-day="3"] input[type=time]').setValue('08:00')
    await w.get('form').trigger('submit')
    await flushPromises()
    expect(w.get('[role=alert]').text()).toContain('Les 7 jours')
  })

  it('asks before leaving with unsaved edits', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
    const { w, router } = await mountPage()
    await w.get('[data-day="3"] input[type=time]').setValue('08:00')
    await router.push('/ailleurs')
    expect(confirm).toHaveBeenCalled()
    expect(router.currentRoute.value.path).toBe('/admin/horaires')
    confirm.mockReturnValue(true)
    await router.push('/ailleurs')
    expect(router.currentRoute.value.path).toBe('/ailleurs')
  })

  it('leaves freely when nothing changed', async () => {
    const confirm = vi.spyOn(window, 'confirm')
    const { router } = await mountPage()
    await router.push('/ailleurs')
    expect(confirm).not.toHaveBeenCalled()
  })
})
