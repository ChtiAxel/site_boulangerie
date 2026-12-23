import { describe, expect, it } from 'vitest'
import { eurosInput, formatPrice, formatTime, parseEuros, splitPrice } from './format'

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

describe('parseEuros', () => {
  it('reads French and English decimals as cents', () => {
    expect(parseEuros('1,30')).toBe(130)
    expect(parseEuros('1.30')).toBe(130)
    expect(parseEuros(' 2 ')).toBe(200)
    expect(parseEuros('0,9')).toBe(90)
    expect(parseEuros('12,5 €')).toBe(1250)
  })
  it('rejects empty, zero, negative, too precise or non numeric input', () => {
    for (const bad of ['', 'abc', '0', '0,00', '-1', '1,234', '1,2,3'])
      expect(parseEuros(bad)).toBeNull()
  })
  it('formats cents for an input field', () => {
    expect(eurosInput(130)).toBe('1,30')
    expect(eurosInput(200)).toBe('2,00')
  })
})
