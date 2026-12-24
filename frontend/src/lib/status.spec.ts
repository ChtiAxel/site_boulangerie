import { describe, expect, it } from 'vitest'
import type { Status } from '@/api/types'
import { statusLabel } from './status'

const base: Status = {
  is_open: false,
  closes_at: null,
  next_opening: null,
  today: { date: '2026-12-18', slots: [], label: null },
}

describe('statusLabel', () => {
  it('open', () => {
    const s = { ...base, is_open: true, closes_at: '2026-12-18T19:30:00+01:00' }
    expect(statusLabel(s, new Date('2026-12-18T10:00:00+01:00'))).toBe(
      'Ouvert — ferme à 19h30',
    )
  })
  it('next opening later today', () => {
    const s = { ...base, next_opening: '2026-12-18T15:30:00+01:00' }
    expect(statusLabel(s, new Date('2026-12-18T13:00:00+01:00'))).toBe(
      'Fermé — ouvre à 15h30',
    )
  })
  it('tomorrow', () => {
    const s = { ...base, next_opening: '2026-12-19T07:00:00+01:00' }
    expect(statusLabel(s, new Date('2026-12-18T20:00:00+01:00'))).toBe(
      'Fermé — ouvre demain à 7h00',
    )
  })
  it('within 6 days uses weekday', () => {
    // 2026-12-22 is a Tuesday
    const s = { ...base, next_opening: '2026-12-22T07:00:00+01:00' }
    expect(statusLabel(s, new Date('2026-12-18T20:00:00+01:00'))).toBe(
      'Fermé — ouvre mardi à 7h00',
    )
  })
  it('later uses date', () => {
    const s = { ...base, next_opening: '2027-08-17T07:00:00+02:00' }
    expect(statusLabel(s, new Date('2026-12-18T20:00:00+01:00'))).toBe(
      'Fermé — ouvre le 17 août à 7h00',
    )
  })
  it('none', () => {
    expect(statusLabel(base, new Date('2026-12-18T20:00:00+01:00'))).toBe('Fermé')
  })
  it('compares days in Europe/Paris, not UTC', () => {
    const s = { ...base, next_opening: '2026-12-18T07:00:00+01:00' }
    expect(statusLabel(s, new Date('2026-12-17T23:30:00Z'))).toBe('Fermé — ouvre à 7h00')
  })
  it('reads the opening time in Paris whatever the offset in the string', () => {
    const s = { ...base, next_opening: '2026-12-18T06:00:00Z' }
    expect(statusLabel(s, new Date('2026-12-18T05:00:00Z'))).toBe('Fermé — ouvre à 7h00')
  })
})
