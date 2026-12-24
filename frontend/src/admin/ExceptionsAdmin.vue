<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { ApiError, api } from '@/api/client'
import type { HoursException, Slot } from '@/api/types'
import { exceptionDates, formatSlots, slotsProblem, todayParis } from '@/lib/hours'
import ConfirmDialog from './ConfirmDialog.vue'
import { useUnauthorizedRedirect } from './session'

const items = ref<HoursException[]>([])
const loading = ref(true)
const failed = ref(false)
const error = ref('') // page-level (load / delete)
const formError = ref('') // next to the form: 409, 422, local checks
const status = ref('')
const saving = ref(false)
const unauthorized = useUnauthorizedRedirect()

const editingId = ref<number | null>(null)
const form = reactive({
  start: '',
  end: '',
  label: '',
  closed: false,
  slots: [{ opens: '07:00', closes: '12:00' }] as Slot[],
})
let endTouched = false

const title = ref<HTMLElement | null>(null)
const formBox = ref<HTMLElement | null>(null)
const confirm = ref<InstanceType<typeof ConfirmDialog> | null>(null)
const toDelete = ref<HoursException | null>(null)
const deleting = ref(false)

const today = computed(() => todayParis())
const upcoming = computed(() =>
  items.value
    .filter((e) => e.end_date >= today.value)
    .sort((a, b) => a.start_date.localeCompare(b.start_date)),
)
const past = computed(() =>
  items.value
    .filter((e) => e.end_date < today.value)
    .sort((a, b) => b.start_date.localeCompare(a.start_date)),
)

function detail(e: unknown) {
  return e instanceof ApiError
    ? e.detail
    : 'Une erreur est survenue. Réessayez dans un instant.'
}

async function load() {
  loading.value = true
  failed.value = false
  error.value = ''
  try {
    items.value = await api.get<HoursException[]>('/admin/exceptions')
  } catch (e) {
    failed.value = true
    if (!unauthorized(e)) error.value = detail(e)
  } finally {
    loading.value = false
  }
}
onMounted(load)

function onStart() {
  // The end date follows the start until the baker picks one on purpose.
  if (!endTouched || !form.end || form.end < form.start) form.end = form.start
}
function onEnd() {
  endTouched = true
}

function setClosed(closed: boolean) {
  form.closed = closed
  if (!closed && !form.slots.length) form.slots = [{ opens: '07:00', closes: '12:00' }]
}
function addSlot() {
  const last = form.slots[form.slots.length - 1]
  form.slots.push(
    last && last.closes < '19:00'
      ? { opens: last.closes, closes: '19:00' }
      : { opens: '14:00', closes: '19:00' },
  )
}
function removeSlot(i: number) {
  form.slots.splice(i, 1)
}

function reset() {
  editingId.value = null
  endTouched = false
  form.start = ''
  form.end = ''
  form.label = ''
  form.closed = false
  form.slots = [{ opens: '07:00', closes: '12:00' }]
  formError.value = ''
}

async function edit(e: HoursException) {
  reset()
  editingId.value = e.id
  endTouched = true
  form.start = e.start_date
  form.end = e.end_date
  form.label = e.label
  form.closed = e.closed
  form.slots = e.closed
    ? [{ opens: '07:00', closes: '12:00' }]
    : e.slots.map((s) => ({ ...s }))
  status.value = ''
  await nextTick()
  formBox.value?.scrollIntoView?.({ block: 'start' })
  formBox.value?.querySelector<HTMLElement>('#exc-start')?.focus()
}

function localProblem(): string {
  if (!form.start) return 'Indiquez la date de début.'
  if (!form.end) return 'Indiquez la date de fin.'
  if (form.end < form.start)
    return 'La date de fin ne peut pas précéder la date de début.'
  if (!form.label.trim()) return 'Indiquez un libellé, par exemple « Jour de l’An ».'
  if (form.label.trim().length > 80)
    return 'Le libellé ne doit pas dépasser 80 caractères.'
  if (!form.closed) {
    if (!form.slots.length)
      return 'Indiquez au moins une plage horaire ou cochez « Fermé toute la journée ».'
    return slotsProblem(form.slots) ?? ''
  }
  return ''
}

async function submit() {
  if (saving.value) return
  status.value = ''
  formError.value = localProblem()
  if (formError.value) return
  const body = {
    start_date: form.start,
    end_date: form.end,
    label: form.label.trim(),
    closed: form.closed,
    slots: form.closed
      ? []
      : form.slots.map((s) => ({ opens: s.opens, closes: s.closes })),
  }
  saving.value = true
  try {
    if (editingId.value) {
      await api.send('PUT', `/admin/exceptions/${editingId.value}`, body)
      status.value = `« ${body.label} » est modifiée.`
    } else {
      await api.send('POST', '/admin/exceptions', body)
      status.value = `« ${body.label} » est ajoutée. Elle apparaît sur la page Infos pratiques.`
    }
    reset()
    await load()
  } catch (e) {
    if (!unauthorized(e)) formError.value = detail(e)
  } finally {
    saving.value = false
  }
}

function askDelete(e: HoursException, ev: Event) {
  toDelete.value = e
  confirm.value?.open(ev.currentTarget as HTMLElement)
}

async function confirmDelete() {
  const e = toDelete.value
  if (!e || deleting.value) return
  deleting.value = true
  try {
    await api.send('DELETE', `/admin/exceptions/${e.id}`)
    items.value = items.value.filter((x) => x.id !== e.id)
    if (editingId.value === e.id) reset()
    confirm.value?.forgetTrigger()
    status.value = `« ${e.label} » est supprimée.`
    confirm.value?.close()
    title.value?.focus()
  } catch (err) {
    confirm.value?.close()
    if (!unauthorized(err)) error.value = detail(err)
    await load()
  } finally {
    deleting.value = false
  }
}
</script>

<template>
  <section class="admin-page">
    <header class="admin-head">
      <h1 ref="title" tabindex="-1">Exceptions</h1>
    </header>
    <p class="admin-muted intro">
      Jours fériés, congés, horaires d’un jour de fête : une exception remplace les
      horaires habituels sur ses dates.
    </p>

    <div role="status" aria-live="polite" class="admin-msg">
      <p v-if="status" class="admin-ok">{{ status }}</p>
    </div>
    <div role="alert" class="admin-msg">
      <p v-if="error" class="admin-error">{{ error }}</p>
    </div>

    <div class="layout">
      <form ref="formBox" class="card" novalidate @submit.prevent="submit">
        <h2>{{ editingId ? 'Modifier l’exception' : 'Nouvelle exception' }}</h2>

        <div class="dates">
          <label class="admin-label" for="exc-start">
            Du
            <input
              id="exc-start"
              v-model="form.start"
              type="date"
              class="admin-input"
              @change="onStart"
              @input="onStart"
            />
          </label>
          <label class="admin-label" for="exc-end">
            Au (inclus)
            <input
              id="exc-end"
              v-model="form.end"
              type="date"
              class="admin-input"
              :min="form.start || undefined"
              @input="onEnd"
            />
          </label>
        </div>

        <label class="admin-label" for="exc-label">
          Libellé
          <input
            id="exc-label"
            v-model="form.label"
            type="text"
            maxlength="80"
            class="admin-input"
            placeholder="Jour de l’An, congés d’été…"
          />
        </label>

        <label class="admin-check">
          <input
            id="exc-closed"
            type="checkbox"
            :checked="form.closed"
            @change="setClosed(($event.target as HTMLInputElement).checked)"
          />
          Fermé toute la journée
        </label>

        <fieldset v-if="!form.closed" class="slots">
          <legend>Horaires spéciaux</legend>
          <div v-for="(s, k) in form.slots" :key="k" class="slot">
            <label class="admin-label">
              <span>Ouverture{{ form.slots.length > 1 ? ` ${k + 1}` : '' }}</span>
              <input v-model="s.opens" type="time" step="900" class="admin-input" />
            </label>
            <label class="admin-label">
              <span>Fermeture{{ form.slots.length > 1 ? ` ${k + 1}` : '' }}</span>
              <input v-model="s.closes" type="time" step="900" class="admin-input" />
            </label>
            <button
              v-if="form.slots.length > 1"
              type="button"
              class="admin-btn secondary"
              :aria-label="`Retirer la plage ${k + 1}`"
              @click="removeSlot(k)"
            >
              Retirer
            </button>
          </div>
          <button
            v-if="form.slots.length < 2"
            type="button"
            class="admin-btn secondary"
            @click="addSlot"
          >
            Ajouter un créneau
          </button>
        </fieldset>

        <div role="alert" data-form-alert>
          <p v-if="formError" class="admin-error">{{ formError }}</p>
        </div>

        <div class="buttons">
          <button type="submit" class="admin-btn" :disabled="saving">
            {{
              saving
                ? 'Enregistrement…'
                : editingId
                  ? 'Enregistrer'
                  : 'Ajouter l’exception'
            }}
          </button>
          <button
            v-if="editingId"
            type="button"
            class="admin-btn secondary"
            @click="reset"
          >
            Annuler la modification
          </button>
        </div>
      </form>

      <div class="lists">
        <p v-if="loading" class="admin-muted">Chargement des exceptions…</p>
        <p v-else-if="failed">
          <button type="button" class="admin-btn secondary" @click="load">
            Réessayer
          </button>
        </p>
        <template v-else>
          <section data-upcoming>
            <h2>À venir</h2>
            <p v-if="!upcoming.length" class="admin-muted">Aucune exception à venir.</p>
            <ul v-else class="list">
              <li v-for="e in upcoming" :key="e.id">
                <div class="what">
                  <strong>{{ e.label }}</strong>
                  <span>{{ exceptionDates(e.start_date, e.end_date) }}</span>
                  <span class="admin-muted">{{
                    e.closed ? 'Fermé toute la journée' : formatSlots(e.slots)
                  }}</span>
                </div>
                <div class="row-actions">
                  <button
                    type="button"
                    class="admin-btn secondary"
                    data-edit
                    :aria-label="`Modifier ${e.label}`"
                    @click="edit(e)"
                  >
                    Modifier
                  </button>
                  <button
                    type="button"
                    class="admin-btn danger secondary"
                    data-delete
                    :aria-label="`Supprimer ${e.label}`"
                    @click="askDelete(e, $event)"
                  >
                    Supprimer
                  </button>
                </div>
              </li>
            </ul>
          </section>

          <details v-if="past.length" data-past class="past">
            <summary>Passées ({{ past.length }})</summary>
            <ul class="list">
              <li v-for="e in past" :key="e.id">
                <div class="what">
                  <strong>{{ e.label }}</strong>
                  <span>{{ exceptionDates(e.start_date, e.end_date) }}</span>
                  <span class="admin-muted">{{
                    e.closed ? 'Fermé toute la journée' : formatSlots(e.slots)
                  }}</span>
                </div>
                <div class="row-actions">
                  <button
                    type="button"
                    class="admin-btn danger secondary"
                    data-delete
                    :aria-label="`Supprimer ${e.label}`"
                    @click="askDelete(e, $event)"
                  >
                    Supprimer
                  </button>
                </div>
              </li>
            </ul>
          </details>
        </template>
      </div>
    </div>

    <ConfirmDialog
      ref="confirm"
      title="Supprimer cette exception ?"
      :busy="deleting"
      @confirm="confirmDelete"
    >
      <p v-if="toDelete">
        « {{ toDelete.label }} » ({{
          exceptionDates(toDelete.start_date, toDelete.end_date)
        }}) sera supprimée. Les horaires habituels s’appliqueront de nouveau. Cette action
        est définitive.
      </p>
    </ConfirmDialog>
  </section>
</template>

<style scoped>
.intro {
  max-width: 44rem;
  margin-bottom: var(--space-4);
}
h2 {
  margin-bottom: var(--space-3);
  font-size: var(--text-lg);
}
.layout {
  display: grid;
  grid-template-columns: minmax(0, 24rem) minmax(0, 1fr);
  gap: var(--space-6);
  align-items: start;
}
.card {
  display: grid;
  gap: var(--space-3);
  padding: var(--space-4);
  border: 1px solid var(--green);
  border-radius: var(--radius);
  background: color-mix(in srgb, #fff 40%, var(--cream));
}
.card h2 {
  margin: 0;
}
.dates {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--space-3);
}
.admin-input {
  width: 100%;
}
.slots {
  display: grid;
  gap: var(--space-3);
  min-width: 0;
  margin: 0;
  padding: var(--space-3);
  border: 1px solid color-mix(in srgb, var(--green) 40%, transparent);
  border-radius: var(--radius);
}
legend {
  padding: 0 var(--space-1);
  font-size: var(--text-sm);
  font-weight: 600;
}
.slot {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: var(--space-3);
}
.slot .admin-label {
  flex: 1 1 7rem;
}
.buttons {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
}
.list {
  margin: 0;
  padding: 0;
  list-style: none;
  border-top: 1px solid var(--gold);
}
.list li {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding: var(--space-3) 0;
  border-bottom: 1px solid color-mix(in srgb, var(--green) 18%, transparent);
}
.what {
  display: grid;
  gap: 2px;
}
.what strong {
  font-size: var(--text-base);
}
.row-actions {
  display: flex;
  gap: var(--space-2);
}
.past {
  margin-top: var(--space-5);
}
.past summary {
  display: flex;
  align-items: center;
  min-height: var(--tap);
  font-weight: 600;
  cursor: pointer;
}
.past .list {
  margin-top: var(--space-2);
}
@media (max-width: 56rem) {
  .layout {
    grid-template-columns: 1fr;
  }
}
</style>
