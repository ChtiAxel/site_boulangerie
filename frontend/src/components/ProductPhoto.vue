<script setup lang="ts">
import { computed } from 'vue'
import type { Photo } from '@/api/types'

const props = withDefaults(
  defineProps<{ photo: Photo; alt: string; sizes?: string; eager?: boolean }>(),
  { sizes: '100vw', eager: false },
)

const srcset = computed(
  () => `${props.photo.s480} 480w, ${props.photo.s960} 960w, ${props.photo.s1600} 1600w`,
)
</script>

<template>
  <img
    class="product-photo"
    :src="photo.s960"
    :srcset="srcset"
    :sizes="sizes"
    :alt="alt"
    :loading="eager ? 'eager' : 'lazy'"
    :fetchpriority="eager ? 'high' : undefined"
    decoding="async"
  />
</template>

<style scoped>
.product-photo {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
</style>
