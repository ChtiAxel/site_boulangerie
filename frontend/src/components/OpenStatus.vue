<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { api } from '@/api/client'
import type { Status } from '@/api/types'
import { statusLabel } from '@/lib/status'

const status = ref<Status | null>(null)
const now = ref(new Date())
let timer: ReturnType<typeof setInterval> | undefined

async function load() {
  try {
    status.value = await api.get<Status>('/status')
    now.value = new Date()
  } catch {
    status.value = null
  }
}

const label = computed(() => (status.value ? statusLabel(status.value, now.value) : ''))

onMounted(() => {
  void load()
  timer = setInterval(() => void load(), 60_000)
})
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <p class="open-status" aria-live="polite">
    <template v-if="status">
      <span class="dot" :class="{ 'is-open': status.is_open }" aria-hidden="true"></span>
      <span class="label">
        <span class="long">{{ label }}</span>
        <span class="short" aria-hidden="true">{{
          status.is_open ? 'Ouvert' : 'Fermé'
        }}</span>
      </span>
    </template>
  </p>
</template>

<style scoped>
.open-status {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  margin: 0;
  color: var(--gold);
  font-size: var(--text-sm);
  font-weight: 600;
  letter-spacing: 0.04em;
}
.dot {
  width: 0.65rem;
  height: 0.65rem;
  flex: none;
  border-radius: 50%;
  background: color-mix(in srgb, var(--cream) 45%, transparent);
}
.dot.is-open {
  background: var(--available);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--available) 28%, transparent);
}
.short {
  display: none;
}
/* Narrow header bar: dot plus one word; the full sentence stays for screen readers. */
@media (max-width: 52rem) {
  .short {
    display: inline;
  }
  .long {
    position: absolute;
    width: 1px;
    height: 1px;
    margin: -1px;
    overflow: hidden;
    clip: rect(0 0 0 0);
    white-space: nowrap;
  }
}
</style>
