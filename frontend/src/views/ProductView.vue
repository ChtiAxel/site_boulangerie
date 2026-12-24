<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ApiError, api } from '@/api/client'
import type { ProductDetail } from '@/api/types'
import AllergenBadges from '@/components/AllergenBadges.vue'
import ProductPhoto from '@/components/ProductPhoto.vue'
import { splitPrice } from '@/lib/format'
import NotFoundView from './NotFoundView.vue'

const SITE = 'Au Pain de Dunkerque'
const route = useRoute()
// The route record this view was mounted for: on leave, route params change before unmount.
const own = route.matched[route.matched.length - 1]
const item = ref<ProductDetail | null>(null)
const state = ref<'loading' | 'ready' | 'missing' | 'error'>('loading')
const price = computed(() => (item.value ? splitPrice(item.value.price_cents) : null))

let seq = 0
async function load() {
  const slug = route.params.slug
  if (typeof slug !== 'string' || !slug || !route.matched.includes(own)) return
  const mine = ++seq
  state.value = 'loading'
  item.value = null
  document.title = `Chargement — ${SITE}`
  try {
    const p = await api.get<ProductDetail>(`/products/${encodeURIComponent(slug)}`)
    if (mine !== seq) return
    item.value = p
    state.value = 'ready'
    document.title = `${p.name} — ${SITE}`
  } catch (e) {
    if (mine !== seq) return
    if (e instanceof ApiError && e.status === 404) {
      state.value = 'missing'
      document.title = `Produit introuvable — ${SITE}`
    } else {
      state.value = 'error'
      document.title = `Erreur — ${SITE}`
    }
  }
}
watch(() => route.params.slug, load, { immediate: true })
// Drop any in-flight response once the page is left.
onBeforeUnmount(() => seq++)
</script>

<template>
  <NotFoundView v-if="state === 'missing'" product />

  <div v-else class="fiche">
    <div v-if="state === 'loading'" class="notice" aria-busy="true">
      <h1 class="visually-hidden">Chargement du produit</h1>
      <p>Chargement du produit…</p>
    </div>
    <div v-else-if="state === 'error'" class="notice">
      <h1 class="visually-hidden">Produit indisponible</h1>
      <p>Ce produit n’a pas pu être chargé. Vérifiez votre connexion puis réessayez.</p>
      <button type="button" class="action" @click="load">Réessayer</button>
      <RouterLink to="/produits" class="back">Retour au catalogue</RouterLink>
    </div>

    <article v-else-if="item && price" class="layout">
      <nav class="crumbs" aria-label="Fil d’Ariane">
        <RouterLink to="/produits">Catalogue</RouterLink>
        <span aria-hidden="true">/</span>
        <RouterLink :to="`/produits?category=${item.category.slug}`">{{
          item.category.name
        }}</RouterLink>
      </nav>

      <figure class="photo">
        <span class="frame" :class="{ 'is-sold-out': item.sold_out }">
          <ProductPhoto
            v-if="item.photo"
            :photo="item.photo"
            :alt="[item.name, item.portion].filter(Boolean).join(', ')"
            sizes="(min-width: 60rem) 36rem, 100vw"
            eager
          />
          <span v-else class="no-photo" aria-hidden="true">{{
            item.name.charAt(0)
          }}</span>
        </span>
        <figcaption v-if="item.photo?.credit" class="credit">
          Photo : {{ item.photo.credit }}
        </figcaption>
      </figure>

      <div class="info">
        <h1>{{ item.name }}</h1>

        <div class="buy">
          <p class="tag" :class="{ 'is-sold-out': item.sold_out }">
            <span class="eyelet" aria-hidden="true"></span>
            <span class="price" :class="{ 'is-struck': item.sold_out }">
              <span class="euros">{{ price.euros }}</span><span class="cents">{{
                price.cents
              }}</span>
            </span>
            <span class="portion">{{ item.portion }}</span>
          </p>
          <p class="avail" :class="item.sold_out ? 'off' : 'on'">
            <span class="dot" aria-hidden="true"></span>
            {{
              item.sold_out
                ? 'Épuisé aujourd’hui — revenez demain'
                : 'Disponible aujourd’hui'
            }}
          </p>
        </div>

        <p v-if="item.description" class="description">{{ item.description }}</p>

        <ul v-if="item.tags.length" class="chips" role="list" aria-label="Étiquettes">
          <li v-for="t in item.tags" :key="t.slug">{{ t.name }}</li>
        </ul>

        <section class="block" aria-labelledby="ingredients">
          <h2 id="ingredients">Ingrédients</h2>
          <p>{{ item.ingredients }}</p>
        </section>

        <section class="block" aria-labelledby="allergenes">
          <h2 id="allergenes">Allergènes</h2>
          <AllergenBadges v-if="item.allergens.length" :allergens="item.allergens" bare />
          <p v-else>Aucun allergène réglementaire</p>
        </section>

        <RouterLink to="/produits" class="back">← Retour au catalogue</RouterLink>
      </div>
    </article>
  </div>
</template>

<style scoped>
.fiche {
  background: var(--green);
  color: var(--cream);
  min-height: 60vh;
  padding: var(--space-6) var(--space-4) var(--space-8);
  /* the footer has its own top margin: cancel it so no cream strip shows between two green bands */
  margin-bottom: calc(var(--space-8) * -1);
}
.layout {
  display: grid;
  gap: var(--space-6);
  max-width: 68rem;
  margin: 0 auto;
}
.crumbs {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
  font-variant-caps: all-small-caps;
  letter-spacing: 0.16em;
  font-size: var(--text-base);
}
.crumbs a,
.back {
  display: inline-flex;
  align-items: center;
  min-height: var(--tap);
  color: var(--cream);
  text-underline-offset: 0.25em;
}
.crumbs a:hover,
.back:hover {
  color: var(--gold);
}
.crumbs a:focus-visible,
.back:focus-visible,
.action:focus-visible {
  outline: 3px solid var(--cream);
  outline-offset: 3px;
}

/* Photo in a double gold frame. */
.photo {
  margin: 0;
  padding: 0 5px;
}
.frame {
  position: relative;
  display: block;
  aspect-ratio: 4 / 5;
  overflow: hidden;
  border: 1px solid var(--gold);
  outline: 1px solid color-mix(in srgb, var(--gold) 60%, transparent);
  outline-offset: 5px;
  background: color-mix(in srgb, var(--cream) 8%, var(--green));
}
.frame :deep(img) {
  transition: transform 0.5s cubic-bezier(0.2, 0.7, 0.2, 1);
}
.frame:hover :deep(img) {
  transform: scale(1.03);
}
.frame.is-sold-out {
  filter: grayscale(0.7) brightness(0.6);
}
.no-photo {
  display: grid;
  place-items: center;
  height: 100%;
  font-family: var(--font-display);
  font-size: 7rem;
  color: color-mix(in srgb, var(--gold) 70%, transparent);
}
.credit {
  margin-top: var(--space-4);
  font-size: var(--text-sm);
  opacity: 0.75;
}

.info {
  display: grid;
  align-content: start;
  gap: var(--space-5);
  min-width: 0;
}
h1 {
  color: var(--gold);
  font-size: var(--text-3xl);
  line-height: 1.05;
  overflow-wrap: anywhere;
}
@media (max-width: 30rem) {
  h1 {
    font-size: 2.25rem;
  }
}

.buy {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-4) var(--space-5);
}
/* The cream price tag, same cut corners and eyelet as the catalogue. */
.tag {
  --cut: 0.85rem;
  position: relative;
  display: flex;
  align-items: baseline;
  gap: var(--space-4);
  margin: 0;
  padding: 1.5rem 1.4rem 0.9rem;
  background: var(--cream);
  color: var(--green);
  clip-path: polygon(
    var(--cut) 0,
    calc(100% - var(--cut)) 0,
    100% var(--cut),
    100% calc(100% - var(--cut)),
    calc(100% - var(--cut)) 100%,
    var(--cut) 100%,
    0 calc(100% - var(--cut)),
    0 var(--cut)
  );
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--gold) 70%, transparent);
  transform: rotate(-1.5deg);
  transition: transform 0.25s ease;
}
.tag:hover {
  transform: rotate(-1.5deg) translateY(-2px);
}
.tag::before {
  content: '';
  position: absolute;
  inset: 4px;
  border: 1px solid color-mix(in srgb, var(--green) 22%, transparent);
  clip-path: inherit;
  pointer-events: none;
}
.eyelet {
  position: absolute;
  top: 0.45rem;
  left: 50%;
  width: 0.6rem;
  height: 0.6rem;
  margin-left: -0.3rem;
  border-radius: 50%;
  background: var(--green);
  box-shadow: 0 0 0 2px var(--gold);
}
.price {
  position: relative;
  font-family: var(--font-display);
  line-height: 1;
  white-space: nowrap;
}
.euros {
  font-size: 3.4rem;
}
.cents {
  font-size: 1.5rem;
  margin-left: 0.05em;
  vertical-align: 1em;
}
.portion {
  font-size: var(--text-sm);
  font-weight: 600;
  white-space: nowrap;
}
.tag.is-sold-out {
  background: color-mix(in srgb, var(--cream) 62%, var(--green));
}
.price.is-struck {
  /* 4.7:1 on the dimmed tag (0.75 gave 3.3:1, under WCAG AA) */
  opacity: 0.95;
}
.price.is-struck::after {
  content: '';
  position: absolute;
  left: -0.15em;
  right: -0.15em;
  top: 55%;
  height: 2px;
  background: currentColor;
  transform: rotate(-8deg);
}

.avail {
  display: flex;
  align-items: flex-start;
  gap: var(--space-2);
  margin: 0;
  font-variant-caps: all-small-caps;
  letter-spacing: 0.12em;
  font-size: var(--text-lg);
  font-weight: 600;
}
.dot {
  flex: none;
  margin-top: 0.5em;
  width: 0.7rem;
  height: 0.7rem;
  border-radius: 50%;
  background: var(--available);
}
.avail.off .dot {
  background: transparent;
  box-shadow: inset 0 0 0 2px var(--cream);
}

.description {
  margin: 0;
  font-size: var(--text-lg);
  line-height: 1.55;
}
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin: 0;
  padding: 0;
  list-style: none;
}
.chips li {
  padding: 0.2rem 0.9rem;
  border: 1px solid var(--gold);
  border-radius: 999px;
  color: var(--gold);
  font-size: var(--text-sm);
  font-weight: 600;
}
.block {
  padding-top: var(--space-4);
  border-top: 1px solid color-mix(in srgb, var(--gold) 55%, transparent);
}
.block h2 {
  margin-bottom: var(--space-2);
  color: var(--gold);
  font-family: var(--font-text);
  font-variant-caps: all-small-caps;
  letter-spacing: 0.16em;
  font-size: var(--text-lg);
  font-weight: 600;
}
.block p {
  margin: 0;
}
.block :deep(.allergens) {
  font-size: var(--text-base);
}
.block :deep(.badge) {
  padding: 0.1rem 0.8rem;
}

.notice {
  display: grid;
  justify-items: center;
  gap: var(--space-4);
  max-width: 34rem;
  margin: var(--space-8) auto;
  text-align: center;
}
.action {
  min-height: var(--tap);
  padding: 0 var(--space-5);
  border: 1px solid var(--gold);
  background: var(--gold);
  color: var(--green);
  font-weight: 600;
  cursor: pointer;
}
.action:active {
  transform: translateY(1px) scale(0.98);
}

@media (max-width: 59.99rem) {
  .frame {
    aspect-ratio: 4 / 3;
  }
}
@media (min-width: 60rem) {
  .fiche {
    padding-top: var(--space-7);
  }
  .layout {
    grid-template-columns: minmax(0, 5fr) minmax(0, 6fr);
    column-gap: var(--space-8);
    align-items: start;
  }
  .crumbs {
    grid-column: 1 / -1;
  }
  .photo {
    position: sticky;
    top: var(--space-5);
  }
}
@media (prefers-reduced-motion: reduce) {
  .frame:hover :deep(img) {
    transform: none;
  }
  .tag:hover {
    transform: rotate(-1.5deg);
  }
  .action:active {
    transform: none;
  }
}
</style>
