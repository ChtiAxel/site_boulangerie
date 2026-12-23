<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ApiError, api } from '@/api/client'
import type { Allergen, Category, ProductSummary, Tag } from '@/api/types'
import AllergenBadges from '@/components/AllergenBadges.vue'
import PriceTag from '@/components/PriceTag.vue'
import { type Filters, filtersFromQuery, filtersToQuery } from '@/lib/filters'

const route = useRoute()
const router = useRouter()
// The route record this view was mounted for: on leave, the URL changes before unmount.
const own = route.matched[route.matched.length - 1]

document.title = 'Nos produits — Au Pain de Dunkerque'

const categories = ref<Category[]>([])
const tags = ref<Tag[]>([])
const allergens = ref<Allergen[]>([])
const products = ref<ProductSummary[]>([])
const state = ref<'loading' | 'ready' | 'error'>('loading')
const staleFilter = ref(false)

const filters = computed<Filters>(() => filtersFromQuery(route.query))
const hasFilters = computed(
  () =>
    !!filters.value.category ||
    filters.value.tags.length > 0 ||
    filters.value.without.length > 0,
)

const count = computed(() => {
  const n = products.value.length
  return n === 0 ? 'Aucun produit' : n === 1 ? '1 produit' : `${n} produits`
})

// One group per category, in the shop's category order.
const groups = computed(() => {
  const order = categories.value.map((c) => c.slug)
  const map = new Map<string, { slug: string; name: string; items: ProductSummary[] }>()
  for (const p of products.value) {
    const g = map.get(p.category.slug) ?? { ...p.category, items: [] }
    g.items.push(p)
    map.set(p.category.slug, g)
  }
  const rank = (s: string) => (order.includes(s) ? order.indexOf(s) : order.length)
  return [...map.values()].sort((a, b) => rank(a.slug) - rank(b.slug))
})

function update(next: Filters) {
  void router.replace({ query: filtersToQuery(next) })
}
function toggleIn(list: string[], v: string) {
  return list.includes(v) ? list.filter((x) => x !== v) : [...list, v]
}
function toggleCategory(slug: string) {
  const f = filters.value
  update({ ...f, category: f.category === slug ? undefined : slug })
}
function toggleTag(slug: string) {
  update({ ...filters.value, tags: toggleIn(filters.value.tags, slug) })
}
function toggleWithout(code: string) {
  update({ ...filters.value, without: toggleIn(filters.value.without, code) })
}
function reset() {
  update({ tags: [], without: [] })
}

let seq = 0
async function load() {
  if (!route.matched.includes(own)) return
  const mine = ++seq
  state.value = 'loading'
  staleFilter.value = false
  try {
    const list = await api.get<ProductSummary[]>(
      '/products',
      filtersToQuery(filters.value),
    )
    if (mine !== seq) return
    products.value = list
    state.value = 'ready'
  } catch (e) {
    if (mine !== seq) return
    // 422: a shared link still carries a category/tag/allergen that no longer exists.
    staleFilter.value = e instanceof ApiError && e.status === 422
    state.value = 'error'
  }
}

function retry() {
  void loadReference()
  void load()
}

async function loadReference() {
  const [c, t, a] = await Promise.allSettled([
    api.get<Category[]>('/categories'),
    api.get<Tag[]>('/tags'),
    api.get<Allergen[]>('/allergens'),
  ])
  if (c.status === 'fulfilled') categories.value = c.value
  if (t.status === 'fulfilled') tags.value = t.value
  if (a.status === 'fulfilled') allergens.value = a.value
}

void loadReference()
// Filters live in the URL: any change (button, back button, shared link) refetches.
watch(() => route.fullPath, load, { immediate: true })
// Drop any in-flight response once the page is left.
onBeforeUnmount(() => seq++)
</script>

<template>
  <div class="catalogue">
    <header class="head">
      <h1>Nos produits</h1>
      <p class="lead">Tout ce qui sort du four, rayon par rayon.</p>
    </header>

    <section class="filters" aria-label="Filtrer les produits">
      <fieldset v-if="categories.length">
        <legend>Rayon</legend>
        <div class="chips">
          <button
            v-for="c in categories"
            :key="c.slug"
            type="button"
            :aria-pressed="filters.category === c.slug ? 'true' : 'false'"
            @click="toggleCategory(c.slug)"
          >
            {{ c.name }}
          </button>
        </div>
      </fieldset>
      <fieldset v-if="tags.length">
        <legend>Étiquettes</legend>
        <div class="chips">
          <button
            v-for="t in tags"
            :key="t.slug"
            type="button"
            :aria-pressed="filters.tags.includes(t.slug) ? 'true' : 'false'"
            @click="toggleTag(t.slug)"
          >
            {{ t.name }}
          </button>
        </div>
      </fieldset>
      <fieldset v-if="allergens.length">
        <legend>Allergènes</legend>
        <div class="chips">
          <button
            v-for="a in allergens"
            :key="a.code"
            type="button"
            :aria-pressed="filters.without.includes(a.code) ? 'true' : 'false'"
            @click="toggleWithout(a.code)"
          >
            Sans {{ a.name.toLowerCase() }}
          </button>
        </div>
      </fieldset>

      <div class="status-row">
        <p class="count" aria-live="polite">{{ state === 'ready' ? count : '' }}</p>
        <button
          v-if="hasFilters && products.length"
          type="button"
          class="reset"
          @click="reset"
        >
          Effacer les filtres
        </button>
      </div>
    </section>

    <section class="results" :aria-busy="state === 'loading' ? 'true' : undefined">
      <p v-if="state === 'error'" class="notice">
        <template v-if="staleFilter">Ce filtre n’existe plus.</template>
        <template v-else>
          Les produits n’ont pas pu être chargés. Vérifiez votre connexion puis réessayez.
        </template>
        <span class="actions">
          <button v-if="!staleFilter" type="button" class="action" @click="retry">
            Réessayer
          </button>
          <button v-if="hasFilters" type="button" class="action" @click="reset">
            Effacer les filtres
          </button>
        </span>
      </p>
      <p v-else-if="state === 'loading' && !products.length" class="notice">
        Chargement des produits…
      </p>
      <p v-else-if="state === 'ready' && !products.length" class="notice">
        Aucun produit ne correspond à ces filtres.
        <button v-if="hasFilters" type="button" class="action" @click="reset">
          Effacer les filtres
        </button>
      </p>

      <template v-else-if="products.length">
        <section
          v-for="g in groups"
          :key="g.slug"
          class="group"
          :aria-labelledby="`rayon-${g.slug}`"
        >
          <h2 :id="`rayon-${g.slug}`">{{ g.name }}</h2>
          <ul class="tags" role="list">
            <li v-for="p in g.items" :key="p.id">
              <PriceTag :product="p" />
              <AllergenBadges :allergens="p.allergens" />
            </li>
          </ul>
        </section>
      </template>
    </section>
  </div>
</template>

<style scoped>
.catalogue {
  background: var(--green);
  color: var(--cream);
  padding-bottom: var(--space-8);
  /* the footer has its own top margin: cancel it so no cream strip shows between two green bands */
  margin-bottom: calc(var(--space-8) * -1);
}
.head {
  display: grid;
  justify-items: center;
  gap: var(--space-2);
  padding: var(--space-8) var(--space-4) var(--space-6);
  text-align: center;
}
h1,
.group h2 {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  color: var(--gold);
}
h1 {
  font-size: var(--text-3xl);
}
h1::before,
h1::after,
.group h2::before,
.group h2::after {
  content: '';
  width: clamp(1.5rem, 6vw, 5rem);
  height: 1px;
  background: currentColor;
}
.group h2 {
  justify-content: center;
  font-size: var(--text-2xl);
  margin-bottom: var(--space-7);
}
@media (max-width: 30rem) {
  h1 {
    font-size: 2.25rem;
  }
  h1::before,
  h1::after {
    display: none;
  }
}
.lead {
  margin: 0;
  font-variant-caps: all-small-caps;
  letter-spacing: 0.16em;
  font-size: var(--text-lg);
}

.filters {
  display: grid;
  gap: var(--space-4);
  max-width: 68rem;
  margin: 0 auto var(--space-8);
  padding: var(--space-5) var(--space-4);
  border-block: 1px solid var(--gold);
}
@media (min-width: 68rem) {
  .filters {
    border: 1px solid var(--gold);
    outline: 1px solid color-mix(in srgb, var(--gold) 60%, transparent);
    outline-offset: 4px;
  }
}
fieldset {
  display: grid;
  gap: var(--space-2);
  min-width: 0;
  margin: 0;
  padding: 0;
  border: 0;
}
legend {
  padding: 0;
  margin-bottom: var(--space-2);
  color: var(--gold);
  font-variant-caps: all-small-caps;
  letter-spacing: 0.16em;
  font-size: var(--text-lg);
}
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}
.chips button {
  min-height: var(--tap);
  padding: 0 var(--space-4);
  border: 1px solid var(--gold);
  border-radius: 999px;
  background: transparent;
  color: var(--cream);
  font-size: var(--text-sm);
  font-weight: 600;
  cursor: pointer;
  transition:
    background 0.2s ease,
    color 0.2s ease,
    transform 0.12s ease;
}
.chips button:hover {
  background: color-mix(in srgb, var(--green) 85%, var(--gold));
}
.chips button[aria-pressed='true'] {
  background: var(--gold);
  color: var(--green);
}
.chips button:active {
  transform: translateY(1px) scale(0.98);
}
.status-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  min-height: var(--tap);
}
.count {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-lg);
  color: var(--gold);
}
.reset,
.action {
  min-height: var(--tap);
  padding: 0 var(--space-4);
  border: 1px solid var(--gold);
  background: var(--gold);
  color: var(--green);
  font-weight: 600;
  cursor: pointer;
}
.reset:active,
.action:active {
  transform: translateY(1px) scale(0.98);
}
.chips button:focus-visible,
.reset:focus-visible,
.action:focus-visible {
  outline: 3px solid var(--cream);
  outline-offset: 3px;
}

.results {
  max-width: 72rem;
  margin: 0 auto;
  padding: 0 var(--space-4);
}
.group + .group {
  margin-top: var(--space-9);
}
.tags {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-7) var(--space-4);
  margin: 0;
  padding: 0;
  list-style: none;
}
@media (min-width: 40rem) {
  .tags {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: var(--space-8) var(--space-6);
  }
}
@media (min-width: 64rem) {
  .tags {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}
.tags li {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}
.tags li :deep(.allergens) {
  padding-left: 0.75rem;
}
.actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: var(--space-3);
}
.notice {
  display: grid;
  justify-items: center;
  gap: var(--space-4);
  max-width: 34rem;
  margin: 0 auto;
  text-align: center;
}
/* Phones: one scrolling row per group keeps the filters from filling the first screen. */
@media (max-width: 40rem) {
  .chips {
    flex-wrap: nowrap;
    /* vertical padding gives the focus ring room inside the scroll box */
    margin: -8px calc(var(--space-4) * -1);
    padding: 8px var(--space-4);
    overflow-x: auto;
    scrollbar-width: none;
  }
  .chips button {
    flex: none;
  }
  .head {
    padding-top: var(--space-7);
  }
}
@media (prefers-reduced-motion: reduce) {
  .chips button:active,
  .reset:active,
  .action:active {
    transform: none;
  }
}
</style>
