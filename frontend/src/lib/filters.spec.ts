import { describe, expect, it } from 'vitest'
import { filtersFromQuery, filtersToQuery } from './filters'

describe('filters', () => {
  it('parses a query', () => {
    expect(
      filtersFromQuery({ category: 'pains', tag: ['bio', 'vegan'], without: 'gluten' }),
    ).toEqual({ category: 'pains', tags: ['bio', 'vegan'], without: ['gluten'] })
  })
  it('parses an empty query', () => {
    expect(filtersFromQuery({})).toEqual({ tags: [], without: [] })
  })
  it('omits empty values', () => {
    expect(filtersToQuery({ tags: [], without: [] })).toEqual({})
  })
  it('round-trips', () => {
    const f = { category: 'pains', tags: ['bio'], without: ['gluten', 'oeufs'] }
    expect(filtersFromQuery(filtersToQuery(f))).toEqual(f)
  })
})
