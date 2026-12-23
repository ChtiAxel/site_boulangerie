import type { Slot } from '@/api/types'
import { formatTime } from './format'

export const WEEKDAYS = [
  'Lundi',
  'Mardi',
  'Mercredi',
  'Jeudi',
  'Vendredi',
  'Samedi',
  'Dimanche',
]

const MONTHS = [
  'janvier',
  'février',
  'mars',
  'avril',
  'mai',
  'juin',
  'juillet',
  'août',
  'septembre',
  'octobre',
  'novembre',
  'décembre',
]

export function formatSlot(s: Slot): string {
  return `${formatTime(s.opens)} – ${formatTime(s.closes)}`
}

export function formatSlots(slots: Slot[]): string {
  return slots.length ? slots.map(formatSlot).join(' · ') : 'Fermé'
}

// Dates are calendar days ("YYYY-MM-DD") already decided in Europe/Paris by the API:
// read them as plain numbers, never through the browser's time zone.
function split(iso: string) {
  const [y, m, d] = iso.split('-').map(Number)
  return { y, m, d }
}

function day(d: number): string {
  return d === 1 ? '1er' : String(d)
}

export function exceptionDates(start: string, end: string): string {
  const a = split(start)
  const b = split(end)
  if (start === end) return `${day(a.d)} ${MONTHS[a.m - 1]}`
  if (a.y !== b.y) {
    return `du ${day(a.d)} ${MONTHS[a.m - 1]} ${a.y} au ${day(b.d)} ${MONTHS[b.m - 1]} ${b.y}`
  }
  if (a.m !== b.m)
    return `du ${day(a.d)} ${MONTHS[a.m - 1]} au ${day(b.d)} ${MONTHS[b.m - 1]}`
  return `du ${day(a.d)} au ${day(b.d)} ${MONTHS[b.m - 1]}`
}

// 0 = Monday, like the API's weekday.
export function weekdayOf(iso: string): number {
  const { y, m, d } = split(iso)
  return (new Date(Date.UTC(y, m - 1, d)).getUTCDay() + 6) % 7
}

/** Today's calendar day in Paris, "YYYY-MM-DD". */
export function todayParis(now: Date = new Date()): string {
  return new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Europe/Paris',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(now)
}

/** First problem found in a day's slots, in French, or null when they are fine. */
export function slotsProblem(slots: Slot[]): string | null {
  if (slots.some((s) => !s.opens || !s.closes)) {
    return 'Renseignez l’heure d’ouverture et de fermeture.'
  }
  if (slots.some((s) => s.opens >= s.closes)) {
    return 'L’heure d’ouverture doit précéder l’heure de fermeture.'
  }
  const ordered = [...slots].sort((a, b) => a.opens.localeCompare(b.opens))
  for (let i = 1; i < ordered.length; i++) {
    if (ordered[i].opens < ordered[i - 1].closes) {
      return 'Les deux plages horaires se chevauchent.'
    }
    // Back-to-back slots are one slot: refused like the API does.
    // Keep in sync with check_slots() in backend/app/hours/schemas.py.
    if (ordered[i].opens === ordered[i - 1].closes) {
      return 'Les deux plages horaires se touchent : fusionnez-les en une seule.'
    }
  }
  return null
}
