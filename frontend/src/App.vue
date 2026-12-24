<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import SiteFooter from '@/components/SiteFooter.vue'
import SiteHeader from '@/components/SiteHeader.vue'

const route = useRoute()
const isAdmin = computed(() => route.path.startsWith('/admin'))
</script>

<template>
  <a class="skip" href="#contenu">Aller au contenu</a>
  <SiteHeader v-if="!isAdmin" />
  <main id="contenu" tabindex="-1">
    <RouterView />
  </main>
  <SiteFooter v-if="!isAdmin" />
</template>

<style>
.skip {
  position: absolute;
  top: 0;
  left: var(--space-4);
  z-index: 100;
  padding: var(--space-2) var(--space-4);
  background: var(--gold);
  color: var(--green);
  font-weight: 600;
  transform: translateY(-120%);
}
.skip:focus {
  transform: none;
}
body.menu-open {
  overflow: hidden;
}
main:focus {
  outline: none;
}
/* Fill the viewport so the footer sits at the bottom of short pages. */
#app {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  min-height: 100svh;
}
#app > main {
  flex: 1 0 auto;
}
</style>
