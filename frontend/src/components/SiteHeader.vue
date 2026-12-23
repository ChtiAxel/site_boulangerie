<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import OpenStatus from './OpenStatus.vue'

const open = ref(false)
const toggle = ref<HTMLButtonElement | null>(null)
const BREAKPOINT = '(max-width: 52rem)'
let mq: MediaQueryList | undefined
const route = useRoute()

watch(
  () => route.fullPath,
  () => (open.value = false),
)
watch(open, (v) => document.body.classList.toggle('menu-open', v))

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape' && open.value) {
    open.value = false
    toggle.value?.focus()
  }
}
// Widening past the breakpoint hides the toggle: close so the scroll lock cannot stay.
function onBreakpoint(e: { matches: boolean }) {
  if (!e.matches) open.value = false
}
onMounted(() => {
  document.addEventListener('keydown', onKey)
  mq = window.matchMedia?.(BREAKPOINT)
  mq?.addEventListener('change', onBreakpoint)
})
onUnmounted(() => {
  document.removeEventListener('keydown', onKey)
  mq?.removeEventListener('change', onBreakpoint)
  document.body.classList.remove('menu-open')
})
</script>

<template>
  <header class="site-header">
    <div class="bar">
      <RouterLink to="/" class="brand">Au Pain de Dunkerque</RouterLink>
      <OpenStatus />
      <button
        ref="toggle"
        type="button"
        class="menu-toggle"
        :aria-expanded="open ? 'true' : 'false'"
        aria-controls="menu-principal"
        :aria-label="open ? 'Fermer le menu' : 'Ouvrir le menu'"
        @click="open = !open"
      >
        <span class="bars" aria-hidden="true"></span>
      </button>
      <div id="menu-principal" class="menu" :class="{ 'is-open': open }">
        <nav aria-label="Navigation principale">
          <RouterLink to="/produits">Nos produits</RouterLink>
          <RouterLink to="/la-maison">La maison</RouterLink>
          <RouterLink to="/infos">Infos pratiques</RouterLink>
        </nav>
      </div>
    </div>
  </header>
</template>

<style scoped>
.site-header {
  position: relative;
  z-index: 30;
  background: var(--green);
  color: var(--cream);
  border-bottom: 3px solid var(--gold);
}
.bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-5);
  max-width: 76rem;
  min-height: 4rem;
  margin: 0 auto;
  padding: 0 var(--space-4);
}
.brand {
  font-family: var(--font-display);
  font-size: var(--text-lg);
  color: var(--gold);
  text-decoration: none;
  line-height: 1.1;
  display: inline-flex;
  align-items: center;
  min-height: var(--tap);
}
.bar > .open-status {
  order: 2;
}
.menu {
  order: 1;
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-5);
}
nav {
  display: flex;
  gap: var(--space-5);
  margin-left: var(--space-4);
}
nav a {
  display: inline-flex;
  align-items: center;
  min-height: var(--tap);
  color: var(--cream);
  font-size: var(--text-sm);
  font-variant-caps: all-small-caps;
  letter-spacing: 0.14em;
  text-decoration: none;
  border-bottom: 2px solid transparent;
}
nav a:hover,
nav a.router-link-active {
  border-bottom-color: var(--gold);
}
.menu-toggle {
  display: none;
}

@media (max-width: 52rem) {
  .menu-toggle {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    position: relative;
    z-index: 2;
    width: var(--tap);
    height: var(--tap);
    padding: 0;
    background: transparent;
    border: 1px solid var(--gold);
    border-radius: var(--radius);
    color: var(--gold);
    cursor: pointer;
  }
  .bars,
  .bars::before,
  .bars::after {
    display: block;
    width: 1.3rem;
    height: 2px;
    background: currentColor;
    transition:
      transform 0.2s,
      background 0.2s;
  }
  .bars {
    position: relative;
  }
  .bars::before,
  .bars::after {
    content: '';
    position: absolute;
    left: 0;
  }
  .bars::before {
    top: -6px;
  }
  .bars::after {
    top: 6px;
  }
  .menu-toggle[aria-expanded='true'] .bars {
    background: transparent;
  }
  .menu-toggle[aria-expanded='true'] .bars::before {
    transform: translateY(6px) rotate(45deg);
  }
  .menu-toggle[aria-expanded='true'] .bars::after {
    transform: translateY(-6px) rotate(-45deg);
  }
  .brand {
    position: relative;
    z-index: 2;
    margin-right: auto;
  }
  .bar {
    gap: var(--space-3);
  }
  .bar > .open-status {
    position: relative;
    z-index: 2;
    order: 0;
  }
  .menu {
    display: none;
  }
  .menu.is-open {
    position: fixed;
    inset: 0;
    z-index: 1;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    justify-content: center;
    gap: var(--space-6);
    padding: 5rem var(--space-5) var(--space-6);
    background: var(--green);
    overflow-y: auto;
  }
  nav {
    flex-direction: column;
    gap: var(--space-3);
    margin: 0;
  }
  nav a {
    font-family: var(--font-display);
    font-variant-caps: normal;
    font-size: var(--text-xl);
    letter-spacing: 0.02em;
    color: var(--cream);
  }
}
</style>
