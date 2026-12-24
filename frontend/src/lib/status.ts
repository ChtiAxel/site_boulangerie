import type { Status } from '@/api/types'

const TZ = 'Europe/Paris'

function parts(date: Date, opts: Intl.DateTimeFormatOptions) {
  const out: Record<string, string> = {}
  for (const p of new Intl.DateTimeFormat('fr-FR', {
    timeZone: TZ,
    ...opts,
  }).formatToParts(date)) {
    out[p.type] = p.value
  }
  return out
}

// Days since epoch of the calendar date in Paris, to compare days.
function parisDayNumber(date: Date): number {
  const p = parts(date, { year: 'numeric', month: 'numeric', day: 'numeric' })
  return Date.UTC(Number(p.year), Number(p.month) - 1, Number(p.day)) / 86_400_000
}

function clock(date: Date): string {
  const p = parts(date, { hour: 'numeric', minute: '2-digit', hourCycle: 'h23' })
  return `${Number(p.hour)}h${p.minute}`
}

export function statusLabel(s: Status, now: Date): string {
  if (s.is_open && s.closes_at) {
    return `Ouvert — ferme à ${clock(new Date(s.closes_at))}`
  }
  if (!s.next_opening) return 'Fermé'
  const next = new Date(s.next_opening)
  const time = clock(next)
  const diff = parisDayNumber(next) - parisDayNumber(now)
  if (diff <= 0) return `Fermé — ouvre à ${time}`
  if (diff === 1) return `Fermé — ouvre demain à ${time}`
  if (diff <= 6) {
    return `Fermé — ouvre ${parts(next, { weekday: 'long' }).weekday} à ${time}`
  }
  const d = parts(next, { day: 'numeric', month: 'long' })
  return `Fermé — ouvre le ${d.day} ${d.month} à ${time}`
}
