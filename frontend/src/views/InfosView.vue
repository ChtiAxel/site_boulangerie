<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '@/api/client'
import type { Hours, Status } from '@/api/types'
import HoursTable from '@/components/HoursTable.vue'
import QuarterMap from '@/components/QuarterMap.vue'
import { exceptionDates, formatSlots, weekdayOf } from '@/lib/hours'
import { SHOP } from '@/lib/shop'

document.title = `Infos pratiques — ${SHOP.name}`

const hours = ref<Hours | null>(null)
const status = ref<Status | null>(null)
const state = ref<'loading' | 'ready' | 'error'>('loading')

const todayWeekday = computed(() =>
  status.value ? weekdayOf(status.value.today.date) : null,
)

const exceptions = computed(() =>
  (hours.value?.exceptions ?? []).map((e) => ({
    id: e.id,
    when: exceptionDates(e.start_date, e.end_date),
    label: e.label,
    hours: e.closed ? 'Fermé' : formatSlots(e.slots),
    closed: e.closed || !e.slots.length,
  })),
)

async function load() {
  state.value = 'loading'
  const [h, s] = await Promise.allSettled([
    api.get<Hours>('/hours'),
    api.get<Status>('/status'),
  ])
  if (s.status === 'fulfilled') status.value = s.value
  if (h.status === 'fulfilled') {
    hours.value = h.value
    state.value = 'ready'
  } else {
    state.value = 'error'
  }
}

onMounted(load)
</script>

<template>
  <div class="infos">
    <section class="hours-band" :aria-busy="state === 'loading' ? 'true' : undefined">
      <header class="head">
        <h1 class="band-title">Infos pratiques</h1>
        <p class="band-lead">Horaires, adresse et plan</p>
      </header>

      <p v-if="state === 'loading'" class="notice">Chargement des horaires…</p>
      <div v-else-if="state === 'error'" class="notice">
        <p>
          Les horaires n’ont pas pu être chargés. Vérifiez votre connexion puis réessayez.
        </p>
        <button type="button" class="btn" @click="load">Réessayer</button>
      </div>

      <div v-else-if="hours" class="hours-grid">
        <section class="panel" aria-labelledby="semaine">
          <h2 id="semaine">Horaires de la semaine</h2>
          <HoursTable :weekly="hours.weekly" :today-weekday="todayWeekday" />
        </section>

        <section class="special" aria-labelledby="exceptions">
          <h2 id="exceptions">Fermetures et horaires spéciaux</h2>
          <ul v-if="exceptions.length" class="exceptions" role="list">
            <li v-for="e in exceptions" :key="e.id">
              <span class="when">{{ e.when }}</span>
              <span class="label">{{ e.label }}</span>
              <span class="what" :class="{ 'is-closed': e.closed }">{{ e.hours }}</span>
            </li>
          </ul>
          <p v-else class="none">
            Aucune fermeture ni horaire spécial de prévu pour le moment.
          </p>
          <p class="note">
            Ces horaires remplacent ceux de la semaine aux dates indiquées.
          </p>
        </section>
      </div>
    </section>

    <section class="find" aria-labelledby="trouver">
      <div class="find-text">
        <h2 id="trouver">Nous trouver</h2>
        <address>
          <span class="street">{{ SHOP.street }}</span>
          <span>{{ SHOP.district }}</span>
          <span>{{ SHOP.city }}</span>
        </address>
        <p class="how">
          La boutique donne sur la rue qui descend vers l’écluse, entre le mail et le quai
          du canal.
        </p>
        <p class="write">
          <span class="small">Une commande, une question ?</span>
          <a :href="`mailto:${SHOP.email}`">{{ SHOP.email }}</a>
        </p>
      </div>
      <figure class="map">
        <QuarterMap />
        <figcaption>Plan dessiné à la main, sans échelle.</figcaption>
      </figure>
    </section>
  </div>
</template>

<style scoped>
.hours-band {
  padding: var(--space-8) var(--space-4) var(--space-8);
  background: var(--green);
  color: var(--cream);
}
.head {
  display: grid;
  justify-items: center;
  gap: var(--space-2);
  margin-bottom: var(--space-7);
}
.notice {
  display: grid;
  justify-items: center;
  gap: var(--space-4);
  max-width: 34rem;
  margin: 0 auto;
  text-align: center;
}
.notice p {
  margin: 0;
}
.hours-grid {
  display: grid;
  gap: var(--space-7);
  max-width: 68rem;
  margin: 0 auto;
}
@media (min-width: 56rem) {
  .hours-grid {
    grid-template-columns: minmax(0, 7fr) minmax(0, 5fr);
    align-items: start;
    gap: var(--space-8);
  }
}
h2 {
  font-size: var(--text-xl);
}

/* The week, posted like a notice on the shop door. */
.panel {
  padding: var(--space-5) var(--space-4) var(--space-4);
  background: var(--cream);
  color: var(--green);
  border: 1px solid var(--gold);
  outline: 1px solid color-mix(in srgb, var(--gold) 60%, transparent);
  outline-offset: 5px;
  margin: 6px;
}
@media (min-width: 40rem) {
  .panel {
    padding: var(--space-6) var(--space-6) var(--space-5);
  }
}
.panel h2 {
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--gold);
  text-align: center;
}

.special h2 {
  color: var(--gold);
  margin-bottom: var(--space-5);
}
.exceptions {
  display: grid;
  gap: var(--space-4);
  margin: 0;
  padding: 0;
  list-style: none;
}
.exceptions li {
  display: grid;
  gap: var(--space-1);
  padding: var(--space-4) 0 var(--space-4) var(--space-4);
  border-left: 2px solid var(--gold);
}
.when {
  font-family: var(--font-display);
  font-size: var(--text-lg);
  color: var(--gold);
  line-height: 1.2;
}
.label {
  font-variant-caps: all-small-caps;
  letter-spacing: 0.14em;
  font-size: var(--text-lg);
  line-height: 1.2;
}
.what {
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.what.is-closed {
  font-style: italic;
}
.none {
  margin: 0;
}
.note {
  margin: var(--space-5) 0 0;
  font-size: var(--text-sm);
  opacity: 0.8;
}

/* Address and drawn map. */
.find {
  display: grid;
  gap: var(--space-6);
  max-width: 68rem;
  margin: 0 auto;
  padding: var(--space-8) var(--space-4) 0;
}
@media (min-width: 56rem) {
  .find {
    grid-template-columns: minmax(0, 4fr) minmax(0, 7fr);
    align-items: center;
    gap: var(--space-8);
  }
}
.find h2 {
  margin-bottom: var(--space-4);
  font-size: var(--text-2xl);
}
address {
  display: grid;
  font-style: normal;
  font-size: var(--text-lg);
  line-height: 1.35;
}
.street {
  font-family: var(--font-display);
  font-size: var(--text-xl);
}
.how {
  margin: var(--space-4) 0 0;
}
.write {
  display: grid;
  margin: var(--space-5) 0 0;
  padding-top: var(--space-4);
  border-top: 1px solid var(--gold);
}
.small {
  font-variant-caps: all-small-caps;
  letter-spacing: 0.14em;
}
.write a {
  display: inline-flex;
  align-items: center;
  min-height: var(--tap);
  font-weight: 600;
  overflow-wrap: anywhere;
  text-underline-offset: 0.25em;
}
.map {
  margin: 0;
}
.map figcaption {
  margin-top: var(--space-2);
  font-size: var(--text-sm);
  font-style: italic;
  text-align: right;
}
.notice .btn:focus-visible {
  outline-color: var(--cream);
}
</style>
