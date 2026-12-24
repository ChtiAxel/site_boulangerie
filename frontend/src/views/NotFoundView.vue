<script setup lang="ts">
import { onMounted } from 'vue'

const props = defineProps<{ product?: boolean }>()
const title = props.product ? 'Produit introuvable' : 'Page introuvable'

onMounted(() => {
  document.title = `${title} — Au Pain de Dunkerque`
})
</script>

<template>
  <div class="missing">
    <h1>{{ title }}</h1>
    <p class="lead">
      {{
        product
          ? 'Ce produit n’est pas (ou plus) en vitrine.'
          : 'Cette page n’existe pas ou a changé d’adresse.'
      }}
    </p>
    <div class="links">
      <RouterLink to="/produits" class="btn">Retour au catalogue</RouterLink>
      <RouterLink to="/" class="btn ghost">Accueil</RouterLink>
    </div>
  </div>
</template>

<style scoped>
.missing {
  display: grid;
  justify-items: center;
  align-content: center;
  gap: var(--space-4);
  min-height: 60vh;
  padding: var(--space-8) var(--space-4);
  background: var(--green);
  color: var(--cream);
  text-align: center;
  /* cancel the footer's top margin so no cream strip shows between two green bands */
  margin-bottom: calc(var(--space-8) * -1);
  padding-bottom: calc(var(--space-8) * 2);
}
h1 {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  color: var(--gold);
  font-size: var(--text-3xl);
}
h1::before,
h1::after {
  content: '';
  width: clamp(1.5rem, 6vw, 5rem);
  height: 1px;
  background: currentColor;
}
.lead {
  margin: 0;
  font-variant-caps: all-small-caps;
  letter-spacing: 0.16em;
  font-size: var(--text-lg);
}
.links {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: var(--space-3);
  margin-top: var(--space-3);
}
.btn {
  display: inline-flex;
  align-items: center;
  min-height: var(--tap);
  padding: 0 var(--space-5);
  border: 1px solid var(--gold);
  background: var(--gold);
  color: var(--green);
  font-weight: 600;
  text-decoration: none;
}
.btn.ghost {
  background: transparent;
  color: var(--cream);
}
.btn:active {
  transform: translateY(1px) scale(0.98);
}
.btn:focus-visible {
  outline: 3px solid var(--cream);
  outline-offset: 3px;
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
@media (prefers-reduced-motion: reduce) {
  .btn:active {
    transform: none;
  }
}
</style>
