<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '@/api/client'
import type { ProductSummary } from '@/api/types'
import ProductPhoto from '@/components/ProductPhoto.vue'
import { heroPhoto } from '@/lib/photos'
import { SHOP } from '@/lib/shop'

document.title = `La maison — ${SHOP.name}`

const street = SHOP.street.charAt(0).toLowerCase() + SHOP.street.slice(1)

// Preferred photos for each spot; any other photo stands in if one is missing.
const STORY = 'pain-de-seigle'
const CRAFTS = [
  {
    slug: 'pain-aux-raisins',
    title: 'Le feuilletage',
    text: 'Le beurre est tourné dans la pâte la veille ; croissants et pains aux raisins sortent du four au petit matin.',
  },
  {
    slug: 'brioche-nanterre',
    title: 'La brioche',
    text: 'Pétrie longuement, montée sans se presser, elle garde une mie filante et le goût du beurre.',
  },
  {
    slug: 'tarte-aux-pommes',
    title: 'Les tartes',
    text: 'Des fruits de saison sur une pâte sablée faite ici, et les classiques du Nord comme la tarte au sucre.',
  },
]

const products = ref<ProductSummary[]>([])
const state = ref<'loading' | 'ready' | 'error'>('loading')

// One product per spot, each photo used once and never the home page's hero photo.
const picks = computed(() => {
  const hero = heroPhoto(products.value.filter((p) => p.featured))
  const pool = products.value.filter((p) => p.photo && p.photo.s960 !== hero?.s960)
  const used = new Set<number>()
  const take = (slug: string) => {
    const p =
      pool.find((x) => x.slug === slug && !used.has(x.id)) ??
      pool.find(
        (x) => !used.has(x.id) && ![STORY, ...CRAFTS.map((c) => c.slug)].includes(x.slug),
      ) ??
      pool.find((x) => !used.has(x.id))
    if (p) used.add(p.id)
    return p ?? null
  }
  const story = take(STORY)
  return { story, crafts: CRAFTS.map((c) => ({ ...c, product: take(c.slug) })) }
})

onMounted(async () => {
  try {
    products.value = await api.get<ProductSummary[]>('/products')
    state.value = 'ready'
  } catch {
    state.value = 'error'
  }
})
</script>

<template>
  <div class="maison" :aria-busy="state === 'loading' ? 'true' : undefined">
    <section class="story" aria-labelledby="maison-titre">
      <header class="head">
        <h1 id="maison-titre" class="band-title">La maison</h1>
        <p class="band-lead">Une boulangerie de quartier</p>
      </header>

      <div class="story-grid" :class="{ 'no-photo': state === 'error' }">
        <figure v-if="state !== 'error'" class="story-photo">
          <span class="gold-frame">
            <ProductPhoto
              v-if="picks.story?.photo"
              :photo="picks.story.photo"
              :alt="picks.story.name"
              sizes="(min-width: 56rem) 34rem, 100vw"
              eager
            />
          </span>
        </figure>

        <div class="story-text">
          <h2>Le pain d’abord</h2>
          <p>
            {{ SHOP.name }}, c’est une boulangerie de quartier, {{ street }}, à deux pas
            du quai. On y fait le pain comme on aime le manger : une pâte qui prend son
            temps, une croûte qui craque, une mie qui tient jusqu’au lendemain.
          </p>
          <p>
            Le matin, la porte s’ouvre sur les baguettes encore tièdes et les
            viennoiseries du jour. L’après-midi, les tartes prennent le relais, et en fin
            de journée on repart avec une miche pour le dîner.
          </p>
          <p>
            Pas de secret bien gardé : de la farine, de l’eau, du sel, du levain, du
            beurre, et surtout du temps. Ce qui sort de nos fours a été pétri, façonné et
            cuit ici.
          </p>
        </div>
      </div>
    </section>

    <section class="craft" aria-labelledby="savoir-faire">
      <h2 id="savoir-faire" class="band-title craft-title">Le savoir-faire</h2>
      <ul class="strip" role="list">
        <li v-for="c in picks.crafts" :key="c.slug">
          <span v-if="state !== 'error'" class="gold-frame">
            <ProductPhoto
              v-if="c.product?.photo"
              :photo="c.product.photo"
              :alt="c.product.name"
              sizes="(min-width: 56rem) 21rem, (min-width: 40rem) 33vw, 100vw"
            />
          </span>
          <h3>{{ c.title }}</h3>
          <p>{{ c.text }}</p>
        </li>
      </ul>
      <p class="links">
        <RouterLink to="/produits" class="btn">Voir nos produits</RouterLink>
        <RouterLink to="/infos" class="btn ghost">Horaires et adresse</RouterLink>
      </p>
    </section>
  </div>
</template>

<style scoped>
.story {
  padding: var(--space-7) var(--space-4) var(--space-8);
  background: var(--green);
  color: var(--cream);
}
.head {
  display: grid;
  justify-items: center;
  gap: var(--space-2);
  margin-bottom: var(--space-7);
}
.story-grid {
  display: grid;
  gap: var(--space-6);
  max-width: 68rem;
  margin: 0 auto;
}
@media (min-width: 56rem) {
  .story-grid {
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    align-items: center;
    gap: var(--space-8);
  }
  .story-grid.no-photo {
    grid-template-columns: minmax(0, 40rem);
    justify-content: center;
  }
}
.story-photo {
  margin: 0;
  padding: 6px;
}
.story-photo .gold-frame {
  aspect-ratio: 5 / 4;
}
.story-text h2 {
  margin-bottom: var(--space-4);
  color: var(--gold);
  font-size: var(--text-2xl);
}
.story-text p {
  margin: 0 0 var(--space-4);
  max-width: 36rem;
}
.story-text p:first-of-type::first-letter {
  float: left;
  margin: 0.08em 0.1em 0 0;
  color: var(--gold);
  font-family: var(--font-display);
  font-size: 3.4em;
  line-height: 0.8;
}

.craft {
  max-width: 68rem;
  margin: 0 auto;
  padding: var(--space-8) var(--space-4) 0;
}
.craft-title {
  margin-bottom: var(--space-6);
  color: var(--green);
  font-size: var(--text-2xl);
}
.strip {
  display: grid;
  gap: var(--space-6);
  margin: 0;
  padding: 0;
  list-style: none;
}
@media (min-width: 40rem) {
  .strip {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
.strip li {
  display: grid;
  align-content: start;
  gap: var(--space-2);
}
.strip .gold-frame {
  aspect-ratio: 4 / 3;
  margin: 6px 6px var(--space-3);
}
.strip h3 {
  font-size: var(--text-lg);
}
.strip p {
  margin: 0;
}
.links {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: var(--space-3);
  margin: var(--space-7) 0 0;
}
</style>
