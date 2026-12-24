import type { Photo, ProductSummary } from '@/api/types'

// The home page's shop-window photo: a bread if one is featured, else any featured photo.
export function heroPhoto(showcase: ProductSummary[]): Photo | null {
  const withPhoto = showcase.filter((p) => p.photo)
  return (
    (withPhoto.find((p) => p.category.slug === 'pains') ?? withPhoto[0])?.photo ?? null
  )
}
