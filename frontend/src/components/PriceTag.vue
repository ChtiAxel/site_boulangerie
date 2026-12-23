<script setup lang="ts">
import { computed } from 'vue'
import type { ProductSummary } from '@/api/types'
import { splitPrice } from '@/lib/format'
import ProductPhoto from './ProductPhoto.vue'

const props = defineProps<{ product: ProductSummary }>()
const price = computed(() => splitPrice(props.product.price_cents))
</script>

<template>
  <RouterLink
    :to="`/produits/${product.slug}`"
    class="price-tag"
    :class="{ 'is-sold-out': product.sold_out }"
  >
    <span class="frame">
      <ProductPhoto
        v-if="product.photo"
        :photo="product.photo"
        :alt="''"
        sizes="(min-width: 60rem) 22rem, (min-width: 40rem) 30vw, 46vw"
      />
      <span v-else class="no-photo" aria-hidden="true">{{ product.name.charAt(0) }}</span>
    </span>
    <span class="tag">
      <span class="eyelet" aria-hidden="true"></span>
      <span class="price">
        <span class="euros">{{ price.euros }}</span><span class="cents">{{
          price.cents
        }}</span>
      </span>
      <span class="name">{{ product.name }}</span>
      <span v-if="product.sold_out" class="visually-hidden">, épuisé aujourd’hui</span>
    </span>
  </RouterLink>
</template>

<style scoped>
.price-tag {
  --cut: 0.85rem;
  display: flex;
  flex-direction: column;
  color: var(--green);
  text-decoration: none;
}

/* Photo in a thin double gold frame, like a shop-window display. */
.frame {
  position: relative;
  display: block;
  aspect-ratio: 4 / 5;
  overflow: hidden;
  border: 1px solid var(--gold);
  outline: 1px solid color-mix(in srgb, var(--gold) 60%, transparent);
  outline-offset: 4px;
  background: color-mix(in srgb, var(--cream) 8%, var(--green));
}
.frame :deep(img) {
  transition: transform 0.5s cubic-bezier(0.2, 0.7, 0.2, 1);
}
.no-photo {
  display: grid;
  place-items: center;
  height: 100%;
  font-family: var(--font-display);
  font-size: 4rem;
  color: color-mix(in srgb, var(--gold) 70%, transparent);
}

/* The cream price tag: cut corners, punched eyelet, pinned over the frame. */
.tag {
  position: relative;
  align-self: flex-start;
  display: flex;
  flex-direction: column;
  min-width: min(11rem, 82%);
  max-width: 88%;
  margin: -2.75rem 0 0 0.75rem;
  padding: 1.4rem 1.1rem 0.85rem;
  background: var(--cream);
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
.tag::before {
  /* inner hairline, like a printed tag border */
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
  align-self: flex-start;
  font-family: var(--font-display);
  line-height: 1;
  white-space: nowrap;
}
.euros {
  font-size: clamp(2.4rem, 1.9rem + 1.6vw, 3.1rem);
}
.cents {
  font-size: clamp(1.05rem, 0.95rem + 0.5vw, 1.35rem);
  margin-left: 0.05em;
  vertical-align: 0.95em;
}
.name {
  margin-top: 0.35rem;
  padding-top: 0.35rem;
  border-top: 1px solid color-mix(in srgb, var(--green) 25%, transparent);
  font-size: var(--text-sm);
  font-weight: 600;
  line-height: 1.25;
}

.price-tag:hover .tag,
.price-tag:focus-visible .tag {
  transform: rotate(-1.5deg) translateY(-2px);
}
.price-tag:hover .frame :deep(img) {
  transform: scale(1.03);
}
.price-tag:focus-visible {
  outline: none;
}
.price-tag:focus-visible .frame {
  outline: 3px solid var(--gold);
  outline-offset: 3px;
}

/* Sold out: the tag stays in the window, dimmed, price struck through. */
.is-sold-out .frame {
  filter: grayscale(0.7) brightness(0.6);
}
.is-sold-out .tag {
  background: color-mix(in srgb, var(--cream) 62%, var(--green));
}
.is-sold-out .price {
  /* 4.7:1 on the dimmed tag (0.75 gave 3.3:1, under WCAG AA) */
  opacity: 0.95;
}
.is-sold-out .price::after {
  /* one stroke across euros and cents, like a pen line on the tag */
  content: '';
  position: absolute;
  left: -0.15em;
  right: -0.15em;
  top: 55%;
  height: 2px;
  background: currentColor;
  transform: rotate(-8deg);
}

@media (prefers-reduced-motion: reduce) {
  .price-tag:hover .tag,
  .price-tag:focus-visible .tag {
    transform: rotate(-1.5deg);
  }
  .price-tag:hover .frame :deep(img) {
    transform: none;
  }
}
</style>
