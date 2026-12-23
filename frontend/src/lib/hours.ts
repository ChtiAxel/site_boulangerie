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
