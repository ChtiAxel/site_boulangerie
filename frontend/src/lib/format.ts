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
