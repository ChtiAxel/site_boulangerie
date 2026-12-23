import { describe, expect, it } from 'vitest'
import { formatPrice, formatTime, splitPrice } from './format'

describe('formatPrice', () => {
  it('formats cents in French', () => {
    expect(formatPrice(130)).toBe('1,30 €')
    expect(formatPrice(1050)).toBe('10,50 €')
    expect(formatPrice(5)).toBe('0,05 €')
  })
})

describe('splitPrice', () => {
  it('splits euros and cents', () => {
    expect(splitPrice(130)).toEqual({ euros: '1', cents: ',30 €' })
    expect(splitPrice(1050)).toEqual({ euros: '10', cents: ',50 €' })
  })
})

describe('formatTime', () => {
  it('drops the leading zero and uses h', () => {
    expect(formatTime('07:00')).toBe('7h00')
    expect(formatTime('19:30')).toBe('19h30')
  })
})
