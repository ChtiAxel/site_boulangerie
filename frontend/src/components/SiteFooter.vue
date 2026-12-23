<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '@/api/client'
import { SHOP } from '@/lib/shop'

const credits = ref<string[]>([])
const creditLine = computed(() =>
  credits.value.length ? `Photos : ${credits.value.join(' · ')}` : '',
)

onMounted(async () => {
  try {
    credits.value = await api.get<string[]>('/credits')
  } catch {
    credits.value = []
  }
})
</script>

<template>
  <footer class="site-footer">
    <div class="inner">
      <div class="cols">
        <div>
          <p class="name">{{ SHOP.name }}</p>
          <address>
            {{ SHOP.street }}<br />{{ SHOP.district }}, {{ SHOP.city }}
          </address>
        </div>
        <nav aria-label="Pied de page">
          <RouterLink to="/produits">Nos produits</RouterLink>
          <RouterLink to="/la-maison">La maison</RouterLink>
          <RouterLink to="/infos">Infos pratiques</RouterLink>
        </nav>
      </div>
      <p v-if="creditLine" class="credits">{{ creditLine }}</p>
      <p class="admin"><RouterLink to="/admin/connexion">Espace boulanger</RouterLink></p>
    </div>
  </footer>
</template>

<style scoped>
.site-footer {
  margin-top: var(--space-8);
  background: var(--green);
  color: var(--cream);
  border-top: 3px solid var(--gold);
}
.inner {
  max-width: 76rem;
  margin: 0 auto;
  padding: var(--space-6) var(--space-4) var(--space-5);
}
.cols {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: var(--space-5);
  padding-bottom: var(--space-5);
  border-bottom: 1px solid color-mix(in srgb, var(--gold) 55%, transparent);
}
.name {
  margin: 0 0 var(--space-2);
  font-family: var(--font-display);
  font-size: var(--text-lg);
  color: var(--gold);
}
address {
  font-style: normal;
}
nav {
  display: flex;
  flex-direction: column;
}
nav a {
  display: inline-flex;
  align-items: center;
  min-height: var(--tap);
  font-variant-caps: all-small-caps;
  letter-spacing: 0.14em;
  text-decoration: none;
}
nav a:hover {
  color: var(--gold);
}
.credits {
  margin: var(--space-4) 0 0;
  font-size: 0.8125rem;
  opacity: 0.8;
}
.admin {
  margin: var(--space-2) 0 0;
  font-size: 0.8125rem;
}
.admin a {
  display: inline-flex;
  align-items: center;
  min-height: var(--tap);
  opacity: 0.7;
}
.admin a:hover {
  opacity: 1;
  color: var(--gold);
}
</style>
