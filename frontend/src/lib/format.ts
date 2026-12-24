export function splitPrice(cents: number): { euros: string; cents: string } {
  const euros = Math.floor(cents / 100)
  const rest = String(cents % 100).padStart(2, '0')
  return { euros: String(euros), cents: `,${rest} €` }
}

export function formatPrice(cents: number): string {
  const p = splitPrice(cents)
  return `${p.euros}${p.cents}`
}

export function formatTime(hhmm: string): string {
  const [h, m] = hhmm.split(':')
  return `${Number(h)}h${m}`
}

/** Parses a typed price ("1,30", "1.3", "2 €") to cents; null when invalid or not positive. */
export function parseEuros(input: string): number | null {
  const s = input.replace(/€/g, '').replace(/\s/g, '')
  const m = /^(\d+)(?:[.,](\d{1,2}))?$/.exec(s)
  if (!m) return null
  const cents = Number(m[1]) * 100 + Number((m[2] ?? '').padEnd(2, '0'))
  return cents > 0 ? cents : null
}

/** Cents to the text shown in a price input: 130 -> "1,30". */
export function eurosInput(cents: number): string {
  return `${Math.floor(cents / 100)},${String(cents % 100).padStart(2, '0')}`
}
