import { describe, expect, it } from 'vitest'
import { exceptionDates, formatSlots, slotsProblem, weekdayOf } from './hours'

describe('formatSlots', () => {
  it('joins slots with a middle dot', () => {
    expect(
      formatSlots([
        { opens: '07:00', closes: '13:00' },
        { opens: '15:30', closes: '19:30' },
      ]),
    ).toBe('7h00 – 13h00 · 15h30 – 19h30')
  })
  it('says Fermé when there is no slot', () => {
    expect(formatSlots([])).toBe('Fermé')
  })
})

describe('exceptionDates', () => {
  it('names a single day', () => {
    expect(exceptionDates('2026-12-24', '2026-12-24')).toBe('24 décembre')
  })
  it('writes 1er for the first of the month', () => {
    expect(exceptionDates('2027-05-01', '2027-05-01')).toBe('1er mai')
  })
  it('shares the month of a range in the same month', () => {
    expect(exceptionDates('2027-08-01', '2027-08-15')).toBe('du 1er au 15 août')
  })
  it('names both months across months', () => {
    expect(exceptionDates('2027-07-28', '2027-08-03')).toBe('du 28 juillet au 3 août')
  })
  it('adds years across years', () => {
    expect(exceptionDates('2026-12-31', '2027-01-02')).toBe(
      'du 31 décembre 2026 au 2 janvier 2027',
    )
  })
})

describe('weekdayOf', () => {
  it('counts from Monday = 0', () => {
    expect(weekdayOf('2026-12-21')).toBe(0)
    expect(weekdayOf('2026-12-23')).toBe(2)
    expect(weekdayOf('2026-12-27')).toBe(6)
  })
})

describe('slotsProblem', () => {
  it('accepts separate slots', () => {
    expect(
      slotsProblem([
        { opens: '07:00', closes: '13:00' },
        { opens: '15:30', closes: '19:30' },
      ]),
    ).toBeNull()
  })
  it('refuses overlapping slots', () => {
    expect(
      slotsProblem([
        { opens: '07:00', closes: '12:00' },
        { opens: '11:00', closes: '14:00' },
      ]),
    ).toBe('Les deux plages horaires se chevauchent.')
  })
  it('refuses back-to-back slots', () => {
    expect(
      slotsProblem([
        { opens: '07:00', closes: '12:00' },
        { opens: '12:00', closes: '14:00' },
      ]),
    ).toBe('Les deux plages horaires se touchent : fusionnez-les en une seule.')
  })
})
