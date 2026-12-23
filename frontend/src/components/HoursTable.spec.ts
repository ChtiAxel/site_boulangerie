// @vitest-environment jsdom
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import type { WeekdayHours } from '@/api/types'
import HoursTable from './HoursTable.vue'

const DAY = [
  { opens: '07:00', closes: '13:00' },
  { opens: '15:30', closes: '19:30' },
]
const weekly: WeekdayHours[] = [
  { weekday: 0, slots: [] },
  { weekday: 1, slots: DAY },
  { weekday: 2, slots: DAY },
  { weekday: 3, slots: DAY },
  { weekday: 4, slots: DAY },
  { weekday: 5, slots: DAY },
  { weekday: 6, slots: [{ opens: '07:00', closes: '12:30' }] },
]

describe('HoursTable', () => {
  it('lists the week from Monday, closed days and two slots', () => {
    const w = mount(HoursTable, { props: { weekly, todayWeekday: 2 } })
    const rows = w.findAll('tbody tr')
    expect(rows).toHaveLength(7)
    expect(rows[0].get('th').text()).toBe('Lundi')
    expect(rows[0].get('td').text()).toBe('Fermé')
    expect(rows[1].get('th').text()).toBe('Mardi')
    expect(rows[1].get('td').text()).toBe('7h00 – 13h00 · 15h30 – 19h30')
    expect(rows[6].get('th').text()).toContain('Dimanche')
    expect(rows[6].get('td').text()).toBe('7h00 – 12h30')
  })

  it('highlights today only', () => {
    const w = mount(HoursTable, { props: { weekly, todayWeekday: 2 } })
    const rows = w.findAll('tbody tr')
    expect(rows[2].classes()).toContain('is-today')
    expect(rows[2].attributes('aria-current')).toBe('date')
    expect(rows[2].get('th').text()).toContain('Aujourd’hui')
    // a space keeps the day name and the marker apart for screen readers
    expect(rows[2].get('th').text()).toBe('Mercredi Aujourd’hui')
    expect(w.findAll('.is-today')).toHaveLength(1)
  })

  it('sorts unordered input and shows a missing day as closed', () => {
    const w = mount(HoursTable, {
      props: { weekly: [weekly[3], weekly[1]], todayWeekday: null },
    })
    const rows = w.findAll('tbody tr')
    expect(rows).toHaveLength(7)
    expect(rows[1].get('td').text()).toBe('7h00 – 13h00 · 15h30 – 19h30')
    expect(rows[2].get('td').text()).toBe('Fermé')
    expect(w.find('.is-today').exists()).toBe(false)
  })
})
