<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { api } from '@/api/client'
import type { Category, ProductSummary, Status } from '@/api/types'
import DevantureHero from '@/components/DevantureHero.vue'
import PriceTag from '@/components/PriceTag.vue'
import { formatTime } from '@/lib/format'
import { heroPhoto } from '@/lib/photos'

const showcase = ref<ProductSummary[]>([])
const showcaseState = ref<'loading' | 'ready' | 'error'>('loading')
const status = ref<Status | null>(null)
const categories = ref<Category[]>([])
const showcaseTitle = ref<HTMLElement | null>(null)

// Available first; Array.prototype.sort is stable, so each group keeps its order.
const sorted = computed(() =>
  [...showcase.value].sort((a, b) => Number(a.sold_out) - Number(b.sold_out)),
)

const hero = computed(() => heroPhoto(showcase.value))

const todaySlots = computed(() =>
  (status.value?.today.slots ?? []).map(
    (s) => `${formatTime(s.opens)} – ${formatTime(s.closes)}`,
  ),
)

const todayDate = computed(() => {
  const d = status.value?.today.date
  if (!d) return ''
  const text = new Intl.DateTimeFormat('fr-FR', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    timeZone: 'UTC',
  }).format(new Date(`${d}T12:00:00Z`))
  return text.charAt(0).toUpperCase() + text.slice(1)
})

function goToShowcase() {
  const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  showcaseTitle.value?.scrollIntoView?.({ behavior: reduce ? 'auto' : 'smooth' })
  showcaseTitle.value?.focus({ preventScroll: true })
}

async function loadShowcase() {
  try {
    showcase.value = await api.get<ProductSummary[]>('/showcase')
    showcaseState.value = 'ready'
  } catch {
    // keep the products already shown if a refresh fails
    if (!showcase.value.length) showcaseState.value = 'error'
  }
}

// The shop window changes at midnight (Paris): check the date once a minute and
// reload the showcase and today's hours as soon as the API reports a new day.
const CHECK_EVERY_MS = 60_000
let timer: ReturnType<typeof setInterval> | undefined
async function checkDate() {
  try {
    const st = await api.get<Status>('/status')
    const changed = status.value !== null && st.today.date !== status.value.today.date
    status.value = st
    if (changed) await loadShowcase()
  } catch {
    // transient network error: try again at the next tick
  }
}

onMounted(async () => {
  const [sc, st, cat] = await Promise.allSettled([
    api.get<ProductSummary[]>('/showcase'),
    api.get<Status>('/status'),
    api.get<Category[]>('/categories'),
  ])
  if (sc.status === 'fulfilled') {
    showcase.value = sc.value
    showcaseState.value = 'ready'
  } else {
    showcaseState.value = 'error'
  }
  if (st.status === 'fulfilled') status.value = st.value
  if (cat.status === 'fulfilled') categories.value = cat.value
  timer = setInterval(checkDate, CHECK_EVERY_MS)
})
onBeforeUnmount(() => clearInterval(timer))
</script>

<template>
  <div class="home">
    <DevantureHero :photo="hero" @showcase="goToShowcase" />

    <section
      id="vitrine"
      class="vitrine"
      aria-labelledby="vitrine-titre"
      :aria-busy="showcaseState === 'loading' ? 'true' : undefined"
    >
      <header class="section-head">
        <h2 id="vitrine-titre" ref="showcaseTitle" tabindex="-1">La vitrine du jour</h2>
        <p v-if="todayDate" class="date">{{ todayDate }}</p>
      </header>

      <ul v-if="sorted.length" class="tags" role="list">
        <li v-for="p in sorted" :key="p.id">
          <PriceTag :product="p" />
        </li>
      </ul>
      <p v-else-if="showcaseState === 'loading'" class="notice">
        Chargement de la vitrine…
      </p>
      <p v-else-if="showcaseState === 'ready'" class="notice">
        Aucun produit en vitrine pour le moment.
        <RouterLink to="/produits">Voir tous nos produits</RouterLink>
      </p>
      <p v-else-if="showcaseState === 'error'" class="notice">
        La vitrine n’a pas pu être chargée. Réessayez dans un instant.
      </p>

      <p v-if="sorted.length" class="all">
        <RouterLink to="/produits">Tous nos produits</RouterLink>
      </p>
    </section>

    <section class="practical" aria-labelledby="pratique-titre">
      <h2 id="pratique-titre" class="visually-hidden">Aujourd’hui à la boutique</h2>
      <div v-if="status" class="today-hours">
        <p v-if="todaySlots.length" class="hours">
          <span class="nowrap">{{ 'Aujourd’hui : ' }}</span>
          <template v-for="(slot, i) in todaySlots" :key="slot">
            <template v-if="i"> · </template><span class="nowrap">{{ slot }}</span>
          </template>
        </p>
        <p v-else class="hours">Fermé aujourd’hui</p>
        <p v-if="status.today.label" class="exception">{{ status.today.label }}</p>
        <RouterLink to="/infos" class="more">Horaires de la semaine</RouterLink>
      </div>

      <nav v-if="categories.length" class="categories" aria-label="Rayons">
        <RouterLink
          v-for="c in categories"
          :key="c.slug"
          :to="{ path: '/produits', query: { category: c.slug } }"
        >
          {{ c.name }}
        </RouterLink>
      </nav>
    </section>
  </div>
</template>

<style scoped>
.vitrine {
  padding: var(--space-8) var(--space-4) var(--space-8);
  background: var(--green);
  color: var(--cream);
}
.section-head {
  display: grid;
  justify-items: center;
  gap: var(--space-2);
  margin-bottom: var(--space-7);
  text-align: center;
}
.section-head h2 {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  color: var(--gold);
  font-size: var(--text-3xl);
}
.section-head h2::before,
.section-head h2::after {
  content: '';
  width: clamp(1.5rem, 6vw, 5rem);
  height: 1px;
  background: currentColor;
}
@media (max-width: 30rem) {
  .section-head h2 {
    font-size: 2.25rem;
  }
  .section-head h2::before,
  .section-head h2::after {
    display: none;
  }
}
.section-head h2:focus {
  outline: none;
}
.date {
  margin: 0;
  font-variant-caps: all-small-caps;
  letter-spacing: 0.2em;
  font-size: var(--text-lg);
}

.tags {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-7) var(--space-4);
  max-width: 68rem;
  margin: 0 auto;
  padding: 0;
  list-style: none;
}
@media (min-width: 40rem) {
  .tags {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: var(--space-8) var(--space-6);
  }
}

.notice {
  max-width: 34rem;
  margin: 0 auto;
  text-align: center;
}
.notice a,
.all a {
  color: var(--gold);
}
.all {
  margin: var(--space-7) 0 0;
  text-align: center;
}
.all a {
  display: inline-flex;
  align-items: center;
  min-height: var(--tap);
  font-variant-caps: all-small-caps;
  letter-spacing: 0.16em;
  font-size: var(--text-lg);
  text-underline-offset: 0.3em;
}

.practical {
  display: grid;
  gap: var(--space-6);
  max-width: 68rem;
  margin: 0 auto;
  padding: var(--space-8) var(--space-4) 0;
}
.today-hours {
  display: grid;
  justify-items: center;
  gap: var(--space-2);
  text-align: center;
}
.hours {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-xl);
  line-height: 1.25;
}
.nowrap {
  white-space: nowrap;
}
.exception {
  margin: 0;
  padding: 0.15rem 0.75rem;
  border: 1px solid var(--green);
  font-weight: 600;
  font-variant-caps: all-small-caps;
  letter-spacing: 0.12em;
}
.more {
  display: inline-flex;
  align-items: center;
  min-height: var(--tap);
  font-weight: 600;
  text-underline-offset: 0.25em;
}

.categories {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-3);
}
@media (min-width: 48rem) {
  .categories {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}
.categories a {
  display: grid;
  place-items: center;
  min-height: 5.5rem;
  padding: var(--space-3);
  border: 1px solid var(--gold);
  outline: 1px solid var(--gold);
  outline-offset: -6px;
  background: var(--green);
  color: var(--gold);
  font-family: var(--font-display);
  font-size: clamp(1.2rem, 0.9rem + 1.2vw, 1.75rem);
  text-align: center;
  overflow-wrap: anywhere;
  text-decoration: none;
  transition:
    transform 0.12s ease,
    background 0.2s ease;
}
.categories a:hover {
  background: color-mix(in srgb, var(--green) 88%, var(--gold));
}
.categories a:active {
  transform: translateY(1px) scale(0.98);
}
@media (prefers-reduced-motion: reduce) {
  .categories a:active {
    transform: none;
  }
}
.categories a:focus-visible {
  outline: 3px solid var(--gold);
  outline-offset: 3px;
}
</style>
