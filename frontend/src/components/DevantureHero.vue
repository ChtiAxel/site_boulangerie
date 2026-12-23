<script setup lang="ts">
import type { Photo } from '@/api/types'
import ProductPhoto from './ProductPhoto.vue'

defineProps<{ photo: Photo | null }>()
const emit = defineEmits<{ showcase: [] }>()
</script>

<template>
  <section class="devanture" aria-labelledby="devanture-titre">
    <div class="backdrop" aria-hidden="true">
      <ProductPhoto v-if="photo" :photo="photo" alt="" sizes="100vw" eager />
    </div>
    <div class="glass">
      <div class="lettering">
        <h1 id="devanture-titre" class="visually-hidden">Au Pain de Dunkerque</h1>
        <!-- Wide screens: the whole name on one gentle arc. -->
        <svg
          class="arc arc--wide"
          viewBox="0 0 1000 300"
          aria-hidden="true"
          focusable="false"
        >
          <defs>
            <path id="devanture-arc" d="M 40 270 A 1100 1100 0 0 1 960 270" />
            <linearGradient id="devanture-or" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stop-color="#f3dc9a" />
              <stop offset="0.55" stop-color="#d2ae57" />
              <stop offset="1" stop-color="#c9a44c" />
            </linearGradient>
          </defs>
          <text class="arc-shadow" dy="3">
            <textPath href="#devanture-arc" startOffset="50%" text-anchor="middle">
              AU PAIN DE DUNKERQUE
            </textPath>
          </text>
          <text fill="url(#devanture-or)">
            <textPath href="#devanture-arc" startOffset="50%" text-anchor="middle">
              AU PAIN DE DUNKERQUE
            </textPath>
          </text>
        </svg>
        <!-- Narrow screens: a two-tier sign, so the letters stay large. -->
        <svg
          class="arc arc--stack"
          viewBox="0 0 600 330"
          aria-hidden="true"
          focusable="false"
        >
          <defs>
            <path id="devanture-arc-haut" d="M 100 140 A 520 520 0 0 1 500 140" />
            <path id="devanture-arc-bas" d="M 10 300 A 900 900 0 0 1 590 300" />
            <!-- own gradient: one inside a display:none svg does not paint -->
            <linearGradient id="devanture-or-2" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stop-color="#f3dc9a" />
              <stop offset="0.55" stop-color="#d2ae57" />
              <stop offset="1" stop-color="#c9a44c" />
            </linearGradient>
          </defs>
          <text class="arc-shadow arc-small" dy="3">
            <textPath href="#devanture-arc-haut" startOffset="50%" text-anchor="middle">
              AU PAIN DE
            </textPath>
          </text>
          <text class="arc-small" fill="url(#devanture-or-2)">
            <textPath href="#devanture-arc-haut" startOffset="50%" text-anchor="middle">
              AU PAIN DE
            </textPath>
          </text>
          <text class="arc-shadow arc-big" dy="3">
            <textPath href="#devanture-arc-bas" startOffset="50%" text-anchor="middle">
              DUNKERQUE
            </textPath>
          </text>
          <text class="arc-big" fill="url(#devanture-or-2)">
            <textPath href="#devanture-arc-bas" startOffset="50%" text-anchor="middle">
              DUNKERQUE
            </textPath>
          </text>
        </svg>
        <p class="trade">
          <span class="rule" aria-hidden="true"></span>
          <span>Boulangerie · Pâtisserie</span>
          <span class="rule" aria-hidden="true"></span>
        </p>
      </div>
      <a class="cta" href="#vitrine" @click.prevent="emit('showcase')"
        >Voir la vitrine du jour</a
      >
    </div>
  </section>
</template>

<style scoped>
.devanture {
  position: relative;
  display: grid;
  min-height: calc(100svh - 4rem - 3px);
  padding: clamp(0.75rem, 2vw, 1.5rem);
  background: var(--green);
  color: var(--cream);
  overflow: hidden;
  isolation: isolate;
}

/* Photo, darkened so the gold lettering keeps >= 4.5:1 everywhere. */
.backdrop {
  position: absolute;
  inset: 0;
  z-index: -1;
}
.backdrop :deep(img) {
  filter: brightness(0.5) contrast(1.1) saturate(1.05);
}
.backdrop::after {
  content: '';
  position: absolute;
  inset: 0;
  background:
    radial-gradient(
      ellipse 60% 55% at 50% 48%,
      rgb(8 22 17 / 0.7),
      rgb(8 22 17 / 0.35) 70%,
      transparent 100%
    ),
    linear-gradient(rgb(16 42 34 / 0.62), rgb(16 42 34 / 0.72));
}

/* The shop window: double gold rule, inner border + outline 5 px out. */
.glass {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: clamp(1.75rem, 4vh, 2.75rem);
  margin: 6px;
  padding: clamp(2rem, 6vh, 4rem) clamp(0.75rem, 3vw, 3rem);
  border: 2px solid var(--gold);
  outline: 1px solid var(--gold);
  outline-offset: 5px;
  text-align: center;
}

.lettering {
  width: min(100%, 62rem);
  animation: devanture-in 0.6s cubic-bezier(0.2, 0.7, 0.2, 1) both;
}
.arc {
  display: block;
  width: 100%;
  height: auto;
  overflow: visible;
}
.arc text {
  font-family: var(--font-display);
  font-size: 76px;
  letter-spacing: 0.06em;
}
.arc--stack {
  display: none;
}
.arc .arc-small {
  font-size: 60px;
  letter-spacing: 0.12em;
}
.arc .arc-big {
  font-size: 96px;
  letter-spacing: 0.02em;
}
@media (max-width: 36rem) {
  .arc--wide {
    display: none;
  }
  .arc--stack {
    display: block;
  }
}
.arc-shadow {
  fill: rgb(6 18 14 / 0.7);
}

.trade {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: clamp(0.6rem, 2vw, 1.25rem);
  margin: clamp(-0.5rem, -1vw, 0rem) 0 0;
  color: var(--gold);
  font-size: clamp(1rem, 0.85rem + 0.8vw, 1.5rem);
  font-weight: 600;
  font-variant-caps: all-small-caps;
  letter-spacing: 0.32em;
  white-space: nowrap;
}
.trade span:not(.rule) {
  margin-right: -0.32em; /* letter-spacing trails the last letter */
}
.rule {
  flex: 0 1 4rem;
  min-width: 1rem;
  height: 1px;
  background: var(--gold);
}

.cta {
  display: inline-flex;
  align-items: center;
  min-height: var(--tap);
  padding: 0.7rem 1.6rem;
  background: var(--gold);
  color: var(--green);
  font-weight: 600;
  letter-spacing: 0.04em;
  text-decoration: none;
  box-shadow:
    0 0 0 1px var(--green),
    0 0 0 2px var(--gold);
  transition:
    transform 0.12s ease,
    background 0.2s ease;
  animation: devanture-in 0.6s 0.15s cubic-bezier(0.2, 0.7, 0.2, 1) both;
}
.cta:hover {
  background: #d8b660;
}
.cta:active {
  transform: translateY(1px) scale(0.98);
}
.cta:focus-visible {
  outline-color: var(--cream);
}

@media (prefers-reduced-motion: reduce) {
  .cta:active {
    transform: none;
  }
}

@keyframes devanture-in {
  /* `translate`, not `transform`: the filled animation must not block :active */
  from {
    opacity: 0;
    translate: 0 12px;
  }
  to {
    opacity: 1;
    translate: none;
  }
}
</style>
