import type { ProductSummary } from '@/api/types'

// Shared test data for component specs.
export function product(over: Partial<ProductSummary> = {}): ProductSummary {
  return {
    id: 1,
    slug: 'baguette-tradition',
    name: 'Baguette tradition',
    price_cents: 130,
    portion: '250 g',
    category: { slug: 'pains', name: 'Pains' },
    tags: [],
    allergens: [],
    photo: {
      s480: '/m/a-480.webp',
      s960: '/m/a-960.webp',
      s1600: '/m/a-1600.webp',
      credit: null,
    },
    featured: true,
    sold_out: false,
    ...over,
  }
}
