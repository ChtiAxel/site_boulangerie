// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, api } from '@/api/client'
import type { Hours, Status } from '@/api/types'
import InfosView from './InfosView.vue'

const DAY = [
  { opens: '07:00', closes: '13:00' },
  { opens: '15:30', closes: '19:30' },
]
const hours: Hours = {
  weekly: [0, 1, 2, 3, 4, 5, 6].map((weekday) => ({
    weekday,
    slots: weekday ? DAY : [],
  })),
  exceptions: [
    {
      id: 1,
      start_date: '2026-12-24',
      end_date: '2026-12-24',
      label: 'Réveillon',
      closed: false,
      slots: [{ opens: '07:00', closes: '16:00' }],
    },
    {
      id: 2,
      start_date: '2027-08-01',
      end_date: '2027-08-15',
      label: 'Congés d’été',
      closed: true,
      slots: [],
    },
  ],
}
const status: Status = {
  is_open: true,
  closes_at: null,
  next_opening: null,
  today: { date: '2026-12-23', slots: DAY, label: null },
}

function mockApi(h: Hours | Error = hours) {
  return vi.spyOn(api, 'get').mockImplementation(async (path: string) => {
    if (path === '/status') return status as never
    if (h instanceof Error) throw h
    return h as never
  })
}

afterEach(() => vi.restoreAllMocks())

describe('InfosView', () => {
  it('shows the week, today, the upcoming exceptions, the address and the map', async () => {
    mockApi()
    const w = mount(InfosView)
    await flushPromises()
    expect(w.findAll('h1')).toHaveLength(1)
    expect(document.title).toBe('Infos pratiques — Au Pain de Dunkerque')
    expect(w.get('.is-today th').text()).toContain('Mercredi')
    const items = w.findAll('.exceptions li').map((li) => li.text())
    expect(items[0]).toContain('24 décembre')
    expect(items[0]).toContain('Réveillon')
    expect(items[0]).toContain('7h00 – 16h00')
    expect(items[1]).toContain('du 1er au 15 août')
    expect(items[1]).toContain('Fermé')
    expect(w.get('address').text()).toContain('Rue de l’Écluse')
    expect(w.get('address').text()).toContain('Quartier du Jeu de Mail')
    expect(w.get('a[href^="mailto:"]').attributes('href')).toMatch(/\.example$/)
    const map = w.get('svg[role="img"]')
    expect(map.attributes('aria-label')).toContain('Au Pain de Dunkerque')
    expect(w.html()).not.toMatch(/(href|src)="https?:/)
  })

  it('says when no exception is planned', async () => {
    mockApi({ ...hours, exceptions: [] })
    const w = mount(InfosView)
    await flushPromises()
    expect(w.text()).toContain('Aucune fermeture ni horaire spécial')
  })

  it('shows a French error with retry', async () => {
    const spy = mockApi(new ApiError(0, 'x'))
    const w = mount(InfosView)
    await flushPromises()
    expect(w.text()).toContain('n’ont pas pu être chargés')
    spy.mockRestore()
    mockApi()
    await w.get('button').trigger('click')
    await flushPromises()
    expect(w.findAll('tbody tr')).toHaveLength(7)
  })
})
