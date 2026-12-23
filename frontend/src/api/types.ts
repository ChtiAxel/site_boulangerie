// Mirrors the public API responses (backend/app/hours/schemas.py, catalog/schemas.py).

export interface Slot {
  opens: string // "HH:MM"
  closes: string
}

export interface Today {
  date: string // "YYYY-MM-DD"
  slots: Slot[]
  label: string | null
}

export interface Status {
  is_open: boolean
  closes_at: string | null // ISO 8601 with offset
  next_opening: string | null
  today: Today
}

export interface WeekdayHours {
  weekday: number // 0 = Monday
  slots: Slot[]
}

export interface HoursException {
  id: number
  start_date: string
  end_date: string
  label: string
  closed: boolean
  slots: Slot[]
}

export interface Hours {
  weekly: WeekdayHours[]
  exceptions: HoursException[]
}

export interface Category {
  id: number
  slug: string
  name: string
}

export interface CategoryRef {
  slug: string
  name: string
}

export interface Tag {
  slug: string
  name: string
}

export interface Allergen {
  code: string
  name: string
}

export interface Photo {
  s480: string
  s960: string
  s1600: string
  credit: string | null
}

export interface ProductSummary {
  id: number
  slug: string
  name: string
  price_cents: number
  portion: string
  category: CategoryRef
  tags: Tag[]
  allergens: Allergen[]
  photo: Photo | null
  featured: boolean
  sold_out: boolean
}

export interface ProductDetail extends ProductSummary {
  description: string
  ingredients: string
}

// Admin responses (backend/app/catalog/schemas.py).
export interface ProductAdmin extends ProductDetail {
  published: boolean
  position: number
  category_id: number
  tag_ids: number[]
}

export interface CategoryAdmin extends Category {
  position: number
}

export interface TagAdmin extends Tag {
  id: number
}

export interface ProductPayload {
  name: string
  description: string
  price_cents: number
  portion: string
  ingredients: string
  category_id: number
  tag_ids: number[]
  allergen_codes: string[]
  featured: boolean
  published: boolean
}
