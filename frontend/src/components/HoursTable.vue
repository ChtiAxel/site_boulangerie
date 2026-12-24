<script setup lang="ts">
import { computed } from 'vue'
import type { WeekdayHours } from '@/api/types'
import { WEEKDAYS, formatSlot } from '@/lib/hours'

const props = defineProps<{ weekly: WeekdayHours[]; todayWeekday: number | null }>()

// Always the full week, Monday first; a day missing from the API is closed.
const rows = computed(() =>
  WEEKDAYS.map((name, i) => ({
    name,
    slots: (props.weekly.find((d) => d.weekday === i)?.slots ?? []).map(formatSlot),
    today: i === props.todayWeekday,
  })),
)
</script>

<template>
  <table class="hours-table">
    <caption class="visually-hidden">
      Horaires d’ouverture de la semaine
    </caption>
    <tbody>
      <tr
        v-for="r in rows"
        :key="r.name"
        :class="{ 'is-today': r.today, 'is-closed': !r.slots.length }"
        :aria-current="r.today ? 'date' : undefined"
      >
        <th scope="row">
          {{ r.name }}
          <span v-if="r.today" class="today">Aujourd’hui</span>
        </th>
        <td>
          <template v-for="(slot, i) in r.slots" :key="slot"
            ><template v-if="i"> · </template
            ><span class="nowrap">{{ slot }}</span></template
          ><template v-if="!r.slots.length">Fermé</template>
        </td>
      </tr>
    </tbody>
  </table>
</template>

<style scoped>
.hours-table {
  width: 100%;
  border-collapse: collapse;
}
tr {
  border-bottom: 1px dotted color-mix(in srgb, var(--green) 45%, transparent);
}
tr:last-child {
  border-bottom: 0;
}
th,
td {
  padding: var(--space-3) var(--space-2);
  vertical-align: baseline;
}
th {
  font-family: var(--font-display);
  font-weight: 400;
  font-size: var(--text-lg);
  text-align: left;
}
td {
  text-align: right;
  font-variant-numeric: tabular-nums;
  font-weight: 600;
}
.nowrap {
  white-space: nowrap;
}
.is-closed td {
  font-weight: 400;
  font-style: italic;
  opacity: 0.75;
}
.is-today {
  background: var(--green);
  color: var(--cream);
}
.is-today th {
  color: var(--gold);
}
.is-today th,
.is-today td {
  padding-inline: var(--space-3);
}
.today {
  display: inline-block;
  margin-left: var(--space-2);
  font-family: var(--font-text);
  font-size: 0.8125rem;
  font-variant-caps: all-small-caps;
  letter-spacing: 0.16em;
  color: var(--cream);
}
@media (max-width: 24rem) {
  th,
  td {
    display: block;
    text-align: left;
  }
  td {
    padding-top: 0;
  }
}
</style>
