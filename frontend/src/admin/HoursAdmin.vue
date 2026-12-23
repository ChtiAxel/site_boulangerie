<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'
import { ApiError, api } from '@/api/client'
import type { Hours, Slot } from '@/api/types'
import { WEEKDAYS, slotsProblem } from '@/lib/hours'
import { useUnauthorizedRedirect } from './session'

interface Day {
  weekday: number
  slots: Slot[]
}

const days = ref<Day[]>([])
const saved = ref('')
const loading = ref(true)
const failed = ref(false)
const saving = ref(false)
const error = ref('')
const status = ref('')
const unauthorized = useUnauthorizedRedirect()

const DEFAULT_SLOT: Slot = { opens: '07:00', closes: '19:00' }

const dirty = computed(() => !loading.value && JSON.stringify(days.value) !== saved.value)
const problems = computed(() => days.value.map((d) => slotsProblem(d.slots)))
const valid = computed(() => problems.value.every((p) => p === null))

function fail(e: unknown) {
  if (unauthorized(e)) return
  error.value =
    e instanceof ApiError
      ? e.detail
      : 'Une erreur est survenue. Réessayez dans un instant.'
}

function apply(h: Hours) {
  days.value = [...h.weekly]
    .sort((a, b) => a.weekday - b.weekday)
    .map((d) => ({ weekday: d.weekday, slots: d.slots.map((s) => ({ ...s })) }))
  saved.value = JSON.stringify(days.value)
}

async function load() {
  loading.value = true
  failed.value = false
  error.value = ''
  try {
    apply(await api.get<Hours>('/hours'))
  } catch (e) {
    failed.value = true
    fail(e)
  } finally {
    loading.value = false
  }
}

function setClosed(d: Day, closed: boolean) {
  status.value = ''
  d.slots = closed ? [] : [{ ...DEFAULT_SLOT }]
}
function addSlot(d: Day) {
  status.value = ''
  const last = d.slots[d.slots.length - 1]
  // Second slot: start after the first one ends, when there is room before midnight.
  d.slots.push(
    last && last.closes < '19:00'
      ? { opens: last.closes, closes: '19:00' }
      : { ...DEFAULT_SLOT },
  )
}
function removeSlot(d: Day, i: number) {
  status.value = ''
  d.slots.splice(i, 1)
}

async function save() {
  if (saving.value || !valid.value) return
  saving.value = true
  error.value = ''
  status.value = ''
  try {
    const body = days.value.map((d) => ({
      weekday: d.weekday,
      slots: d.slots.map((s) => ({ opens: s.opens, closes: s.closes })),
    }))
    const out = await api.send<Hours['weekly']>('PUT', '/admin/hours/weekly', body)
    saved.value = JSON.stringify(days.value)
    if (Array.isArray(out)) apply({ weekly: out, exceptions: [] })
    status.value = 'Horaires enregistrés. Ils sont visibles sur le site.'
  } catch (e) {
    fail(e)
  } finally {
    saving.value = false
  }
}

const LEAVE =
  'Des modifications ne sont pas enregistrées. Quitter cette page quand même ?'
onBeforeRouteLeave(() => {
  if (dirty.value && !window.confirm(LEAVE)) return false
})
function onUnload(e: BeforeUnloadEvent) {
  if (dirty.value) e.preventDefault()
}

onMounted(() => {
  window.addEventListener('beforeunload', onUnload)
  void load()
})
onBeforeUnmount(() => window.removeEventListener('beforeunload', onUnload))
</script>

<template>
  <section class="admin-page">
    <header class="admin-head">
      <h1>Horaires</h1>
    </header>
    <p class="admin-muted intro">
      Horaires habituels de la semaine. Pour un jour férié ou des vacances, utilisez la
      page « Exceptions ».
    </p>

    <div role="alert" class="admin-msg">
      <p v-if="error" class="admin-error">{{ error }}</p>
    </div>
    <div role="status" aria-live="polite" class="admin-msg">
      <p v-if="status" class="admin-ok">{{ status }}</p>
    </div>

    <p v-if="loading" class="admin-muted">Chargement des horaires…</p>
    <p v-else-if="failed">
      <button type="button" class="admin-btn secondary" @click="load">Réessayer</button>
    </p>

    <form v-else novalidate @submit.prevent="save">
      <ul class="week">
        <li
          v-for="(d, i) in days"
          :key="d.weekday"
          :data-day="d.weekday"
          :class="{ closed: !d.slots.length }"
        >
          <div class="name">
            <h2>{{ WEEKDAYS[d.weekday] }}</h2>
            <label class="admin-check">
              <input
                type="checkbox"
                :checked="!d.slots.length"
                :aria-label="`${WEEKDAYS[d.weekday]} : fermé`"
                @change="setClosed(d, ($event.target as HTMLInputElement).checked)"
              />
              Fermé
            </label>
          </div>

          <div class="slots">
            <p v-if="!d.slots.length" class="admin-muted none">Fermé toute la journée</p>
            <div v-for="(s, k) in d.slots" :key="k" class="slot">
              <label class="admin-label">
                <span>Ouverture{{ d.slots.length > 1 ? ` ${k + 1}` : '' }}</span>
                <input
                  v-model="s.opens"
                  type="time"
                  step="900"
                  class="admin-input"
                  :aria-label="`${WEEKDAYS[d.weekday]}, plage ${k + 1} : ouverture`"
                  :aria-invalid="problems[i] ? 'true' : undefined"
                />
              </label>
              <label class="admin-label">
                <span>Fermeture{{ d.slots.length > 1 ? ` ${k + 1}` : '' }}</span>
                <input
                  v-model="s.closes"
                  type="time"
                  step="900"
                  class="admin-input"
                  :aria-label="`${WEEKDAYS[d.weekday]}, plage ${k + 1} : fermeture`"
                  :aria-invalid="problems[i] ? 'true' : undefined"
                />
              </label>
              <button
                type="button"
                class="admin-btn secondary"
                data-remove
                :aria-label="`Supprimer la plage ${k + 1} du ${WEEKDAYS[d.weekday].toLowerCase()}`"
                @click="removeSlot(d, k)"
              >
                Retirer
              </button>
            </div>
            <button
              v-if="d.slots.length && d.slots.length < 2"
              type="button"
              class="admin-btn secondary add"
              data-add
              :aria-label="`Ajouter un créneau le ${WEEKDAYS[d.weekday].toLowerCase()}`"
              @click="addSlot(d)"
            >
              Ajouter un créneau
            </button>
            <p v-if="problems[i]" class="problem">{{ problems[i] }}</p>
          </div>
        </li>
      </ul>

      <div class="bar">
        <button type="submit" class="admin-btn" :disabled="saving || !valid || !dirty">
          {{ saving ? 'Enregistrement…' : 'Enregistrer la semaine' }}
        </button>
        <span v-if="dirty" class="admin-muted">Modifications non enregistrées.</span>
      </div>
    </form>
  </section>
</template>

<style scoped>
.intro {
  max-width: 44rem;
  margin-bottom: var(--space-4);
}
.week {
  margin: 0;
  padding: 0;
  list-style: none;
  border-top: 1px solid var(--gold);
}
.week > li {
  display: grid;
  grid-template-columns: 13rem 1fr;
  gap: var(--space-2) var(--space-5);
  padding: var(--space-3) 0;
  border-bottom: 1px solid color-mix(in srgb, var(--green) 18%, transparent);
}
.name {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
}
.name h2 {
  margin: 0;
  font-size: var(--text-lg);
}
.slots {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: var(--space-3) var(--space-5);
}
.slot {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: var(--space-3);
}
.none {
  align-self: center;
  margin: 0;
}
.problem {
  flex-basis: 100%;
  margin: 0;
  color: #6b1f16;
  font-size: var(--text-sm);
  font-weight: 600;
}
.slot .admin-input {
  width: 8rem;
}
.add {
  margin-left: auto;
}
.bar {
  position: sticky;
  bottom: 0;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-4);
  margin-top: var(--space-4);
  padding: var(--space-3) 0;
  background: var(--cream);
  border-top: 1px solid color-mix(in srgb, var(--green) 25%, transparent);
}
@media (max-width: 48rem) {
  .week > li {
    grid-template-columns: 1fr;
  }
  .add {
    margin-left: 0;
  }
  .slot {
    gap: var(--space-2);
  }
  .slot .admin-input {
    width: 7rem;
  }
}
</style>
