<script setup lang="ts">
import type { Allergen } from '@/api/types'

defineProps<{ allergens: Allergen[]; bare?: boolean }>()
</script>

<template>
  <p v-if="allergens.length" class="allergens">
    <span v-if="!bare" class="lead">Contient</span>
    <span v-for="a in allergens" :key="a.code" class="badge">{{ a.name }}</span>
  </p>
</template>

<style scoped>
.allergens {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-1) var(--space-2);
  margin: 0;
  font-size: var(--text-sm);
}
.lead {
  font-variant-caps: all-small-caps;
  letter-spacing: 0.12em;
  opacity: 0.85;
}
.badge {
  padding: 0 0.55rem;
  border: 1px solid color-mix(in srgb, currentColor 55%, transparent);
  border-radius: 999px;
  line-height: 1.5;
}
</style>
