import type { LocationQuery } from 'vue-router'

export interface Filters {
  category?: string
  tags: string[]
  without: string[]
}

function list(v: LocationQuery[string] | undefined): string[] {
  const arr = Array.isArray(v) ? v : v == null ? [] : [v]
  return arr.filter((x): x is string => typeof x === 'string' && x !== '')
}

export function filtersFromQuery(q: LocationQuery): Filters {
  const category = list(q.category)[0]
  const f: Filters = { tags: list(q.tag), without: list(q.without) }
  if (category) f.category = category
  return f
}

export function filtersToQuery(f: Filters): Record<string, string | string[]> {
  const q: Record<string, string | string[]> = {}
  if (f.category) q.category = f.category
  if (f.tags.length) q.tag = f.tags
  if (f.without.length) q.without = f.without
  return q
}
