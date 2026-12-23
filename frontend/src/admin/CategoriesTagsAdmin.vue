<script setup lang="ts">
import { nextTick, onMounted, ref } from 'vue'
import { ApiError, api } from '@/api/client'
import type { CategoryAdmin, TagAdmin } from '@/api/types'
import ConfirmDialog from './ConfirmDialog.vue'
import { useUnauthorizedRedirect } from './session'

type Kind = 'category' | 'tag'
type Item = (CategoryAdmin | TagAdmin) & { kind: Kind }

const categories = ref<CategoryAdmin[]>([])
const tags = ref<TagAdmin[]>([])
const loading = ref(true)
const failed = ref(false)
const error = ref('')
const status = ref('')
const busy = ref(false)
const unauthorized = useUnauthorizedRedirect()

const newCategory = ref('')
const newTag = ref('')
const renaming = ref<{ kind: Kind; id: number } | null>(null)
const renameValue = ref('')

const root = ref<HTMLElement | null>(null)
const title = ref<HTMLElement | null>(null)
const confirm = ref<InstanceType<typeof ConfirmDialog> | null>(null)
const toDelete = ref<Item | null>(null)
const deleting = ref(false)

function fail(e: unknown) {
  if (unauthorized(e)) return
  error.value =
    e instanceof ApiError
      ? e.detail
      : 'Une erreur est survenue. Réessayez dans un instant.'
}

async function load() {
  loading.value = true
  failed.value = false
  error.value = ''
  try {
    const [c, t] = await Promise.all([
      api.get<CategoryAdmin[]>('/admin/categories'),
      api.get<TagAdmin[]>('/admin/tags'),
    ])
    categories.value = c
    tags.value = t
  } catch (e) {
    failed.value = true
    fail(e)
  } finally {
    loading.value = false
  }
}
onMounted(load)

async function addCategory() {
  const name = newCategory.value.trim()
  if (!name || busy.value) return
  busy.value = true
  error.value = ''
  status.value = ''
  try {
    const position = categories.value.length
    const c = await api.send<CategoryAdmin>('POST', '/admin/categories', {
      name,
      position,
    })
    categories.value.push({ ...c, position: c.position ?? position })
    newCategory.value = ''
    status.value = `Catégorie « ${c.name} » ajoutée.`
  } catch (e) {
    fail(e)
  } finally {
    busy.value = false
  }
}

async function addTag() {
  const name = newTag.value.trim()
  if (!name || busy.value) return
  busy.value = true
  error.value = ''
  status.value = ''
  try {
    const t = await api.send<TagAdmin>('POST', '/admin/tags', { name })
    tags.value.push(t)
    newTag.value = ''
    status.value = `Étiquette « ${t.name} » ajoutée.`
  } catch (e) {
    fail(e)
  } finally {
    busy.value = false
  }
}

async function startRename(kind: Kind, item: { id: number; name: string }) {
  renaming.value = { kind, id: item.id }
  renameValue.value = item.name
  error.value = ''
  await nextTick()
  root.value?.querySelector<HTMLInputElement>('[data-rename-input]')?.focus()
}

function stopRename(focusId?: string) {
  renaming.value = null
  if (focusId)
    void nextTick(() => root.value?.querySelector<HTMLElement>(focusId)?.focus())
}

async function saveRename(kind: Kind, item: CategoryAdmin | TagAdmin) {
  const name = renameValue.value.trim()
  if (!name || busy.value) return
  busy.value = true
  error.value = ''
  status.value = ''
  try {
    if (kind === 'category') {
      const c = item as CategoryAdmin
      // The API replaces name and position together: keep the position.
      await api.send('PUT', `/admin/categories/${c.id}`, { name, position: c.position })
    } else {
      await api.send('PUT', `/admin/tags/${item.id}`, { name })
    }
    item.name = name
    status.value = `« ${name} » est renommé.`
    stopRename(`[data-rename-btn="${kind}:${item.id}"]`)
  } catch (e) {
    fail(e)
  } finally {
    busy.value = false
  }
}

async function move(c: CategoryAdmin, dir: -1 | 1) {
  if (busy.value) return
  const before = categories.value
  const i = before.findIndex((x) => x.id === c.id)
  const j = i + dir
  if (j < 0 || j >= before.length) return
  const after = [...before]
  ;[after[i], after[j]] = [after[j], after[i]]
  // Renumber 0..n-1 and send only the categories whose position changed.
  const changed = after.map((x, k) => ({ x, k })).filter(({ x, k }) => x.position !== k)
  categories.value = after.map((x, k) => ({ ...x, position: k }))
  busy.value = true
  error.value = ''
  status.value = ''
  await nextTick()
  refocus(c.id, dir)
  try {
    for (const { x, k } of changed) {
      await api.send('PUT', `/admin/categories/${x.id}`, { name: x.name, position: k })
    }
    status.value = `« ${c.name} » est maintenant en position ${j + 1} sur ${after.length}.`
  } catch (e) {
    fail(e)
    await load()
  } finally {
    busy.value = false
  }
}

function refocus(id: number, dir: -1 | 1) {
  const same = root.value?.querySelector<HTMLButtonElement>(
    `[data-cat="${id}"] [data-move="${dir}"]`,
  )
  const other = root.value?.querySelector<HTMLButtonElement>(
    `[data-cat="${id}"] [data-move="${-dir}"]`,
  )
  ;(same && !same.disabled ? same : other)?.focus()
}

function askDelete(kind: Kind, item: CategoryAdmin | TagAdmin, ev: Event) {
  toDelete.value = { ...item, kind }
  confirm.value?.open(ev.currentTarget as HTMLElement)
}

async function confirmDelete() {
  const d = toDelete.value
  if (!d || deleting.value) return
  deleting.value = true
  error.value = ''
  status.value = ''
  try {
    await api.send(
      'DELETE',
      d.kind === 'category' ? `/admin/categories/${d.id}` : `/admin/tags/${d.id}`,
    )
    if (d.kind === 'category')
      categories.value = categories.value.filter((x) => x.id !== d.id)
    else tags.value = tags.value.filter((x) => x.id !== d.id)
    confirm.value?.forgetTrigger()
    status.value = `« ${d.name} » est supprimé.`
    confirm.value?.close()
    title.value?.focus()
  } catch (e) {
    // 409 « Cette catégorie contient encore des produits »: shown, nothing removed.
    confirm.value?.close()
    fail(e)
  } finally {
    deleting.value = false
  }
}
</script>

<template>
  <section ref="root" class="admin-page">
    <header class="admin-head">
      <h1 ref="title" tabindex="-1">Catégories et étiquettes</h1>
    </header>

    <div role="alert" class="admin-msg">
      <p v-if="error" class="admin-error">{{ error }}</p>
    </div>
    <div role="status" aria-live="polite" class="admin-msg">
      <p v-if="status" class="admin-ok">{{ status }}</p>
    </div>

    <p v-if="loading" class="admin-muted">Chargement…</p>
    <p v-else-if="failed">
      <button type="button" class="admin-btn secondary" @click="load">Réessayer</button>
    </p>

    <div v-else class="cols">
      <section aria-labelledby="cat-h">
        <h2 id="cat-h">Catégories</h2>
        <p class="admin-muted">
          L’ordre ci-dessous est celui du menu de la page Produits.
        </p>
        <ul class="list">
          <li v-for="(c, i) in categories" :key="c.id" :data-cat="c.id">
            <form
              v-if="renaming?.kind === 'category' && renaming.id === c.id"
              class="rename"
              @submit.prevent="saveRename('category', c)"
              @keydown.esc="stopRename(`[data-rename-btn='category:${c.id}']`)"
            >
              <label class="admin-label">
                <span class="sr-only">Nouveau nom de la catégorie {{ c.name }}</span>
                <input
                  v-model="renameValue"
                  class="admin-input"
                  maxlength="100"
                  data-rename-input
                />
              </label>
              <button type="submit" class="admin-btn" :disabled="busy">
                Enregistrer
              </button>
              <button
                type="button"
                class="admin-btn secondary"
                @click="stopRename(`[data-rename-btn='category:${c.id}']`)"
              >
                Annuler
              </button>
            </form>
            <template v-else>
              <span class="name">{{ c.name }}</span>
              <span class="row-actions">
                <button
                  type="button"
                  class="icon"
                  data-move="-1"
                  :aria-label="`Monter ${c.name}`"
                  :disabled="i === 0 || busy"
                  @click="move(c, -1)"
                >
                  <span aria-hidden="true">↑</span>
                </button>
                <button
                  type="button"
                  class="icon"
                  data-move="1"
                  :aria-label="`Descendre ${c.name}`"
                  :disabled="i === categories.length - 1 || busy"
                  @click="move(c, 1)"
                >
                  <span aria-hidden="true">↓</span>
                </button>
                <button
                  type="button"
                  class="admin-btn secondary"
                  data-rename
                  :data-rename-btn="`category:${c.id}`"
                  :aria-label="`Renommer ${c.name}`"
                  @click="startRename('category', c)"
                >
                  Renommer
                </button>
                <button
                  type="button"
                  class="admin-btn danger secondary"
                  data-delete
                  :aria-label="`Supprimer ${c.name}`"
                  @click="askDelete('category', c, $event)"
                >
                  Supprimer
                </button>
              </span>
            </template>
          </li>
        </ul>
        <form class="add" data-new-category-form @submit.prevent="addCategory">
          <label class="admin-label" for="new-category">
            Nouvelle catégorie
            <input
              id="new-category"
              v-model="newCategory"
              class="admin-input"
              maxlength="100"
            />
          </label>
          <button type="submit" class="admin-btn" :disabled="busy || !newCategory.trim()">
            Ajouter
          </button>
        </form>
      </section>

      <section aria-labelledby="tag-h">
        <h2 id="tag-h">Étiquettes</h2>
        <p class="admin-muted">
          Ex. « Bio », « Nouveau ». Supprimer une étiquette la retire des produits.
        </p>
        <p v-if="!tags.length" class="admin-muted">Aucune étiquette.</p>
        <ul v-else class="list">
          <li v-for="t in tags" :key="t.id" :data-tag="t.id">
            <form
              v-if="renaming?.kind === 'tag' && renaming.id === t.id"
              class="rename"
              @submit.prevent="saveRename('tag', t)"
              @keydown.esc="stopRename(`[data-rename-btn='tag:${t.id}']`)"
            >
              <label class="admin-label">
                <span class="sr-only">Nouveau nom de l’étiquette {{ t.name }}</span>
                <input
                  v-model="renameValue"
                  class="admin-input"
                  maxlength="100"
                  data-rename-input
                />
              </label>
              <button type="submit" class="admin-btn" :disabled="busy">
                Enregistrer
              </button>
              <button
                type="button"
                class="admin-btn secondary"
                @click="stopRename(`[data-rename-btn='tag:${t.id}']`)"
              >
                Annuler
              </button>
            </form>
            <template v-else>
              <span class="name">{{ t.name }}</span>
              <span class="row-actions">
                <button
                  type="button"
                  class="admin-btn secondary"
                  data-rename
                  :data-rename-btn="`tag:${t.id}`"
                  :aria-label="`Renommer ${t.name}`"
                  @click="startRename('tag', t)"
                >
                  Renommer
                </button>
                <button
                  type="button"
                  class="admin-btn danger secondary"
                  data-delete
                  :aria-label="`Supprimer ${t.name}`"
                  @click="askDelete('tag', t, $event)"
                >
                  Supprimer
                </button>
              </span>
            </template>
          </li>
        </ul>
        <form class="add" data-new-tag-form @submit.prevent="addTag">
          <label class="admin-label" for="new-tag">
            Nouvelle étiquette
            <input id="new-tag" v-model="newTag" class="admin-input" maxlength="100" />
          </label>
          <button type="submit" class="admin-btn" :disabled="busy || !newTag.trim()">
            Ajouter
          </button>
        </form>
      </section>
    </div>

    <ConfirmDialog
      ref="confirm"
      :title="
        toDelete?.kind === 'tag'
          ? 'Supprimer cette étiquette ?'
          : 'Supprimer cette catégorie ?'
      "
      :busy="deleting"
      @confirm="confirmDelete"
    >
      <p v-if="toDelete?.kind === 'tag'">
        « {{ toDelete.name }} » sera retirée de tous les produits. Cette action est
        définitive.
      </p>
      <p v-else-if="toDelete">
        « {{ toDelete.name }} » sera supprimée. Une catégorie qui contient encore des
        produits ne peut pas être supprimée.
      </p>
    </ConfirmDialog>
  </section>
</template>

<style scoped>
.cols {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-6);
  align-items: start;
}
h2 {
  margin-bottom: var(--space-2);
  padding-bottom: var(--space-1);
  border-bottom: 1px solid var(--gold);
  font-size: var(--text-lg);
}
.list {
  margin: var(--space-3) 0;
  padding: 0;
  list-style: none;
}
.list li {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2) var(--space-3);
  padding: var(--space-2) 0;
  border-bottom: 1px solid color-mix(in srgb, var(--green) 18%, transparent);
}
.name {
  font-size: var(--text-base);
  font-weight: 600;
}
.row-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}
.row-actions .admin-btn {
  padding: 0 var(--space-3);
}
.icon {
  width: var(--tap);
  height: var(--tap);
  border: 1px solid var(--green);
  border-radius: var(--radius);
  background: transparent;
  font-size: 1.25rem;
  cursor: pointer;
}
.icon:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}
.rename {
  display: flex;
  flex: 1;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
}
.rename .admin-label {
  flex: 1 1 10rem;
}
.rename .admin-input {
  width: 100%;
}
.add {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: var(--space-3);
  margin-top: var(--space-4);
}
.add .admin-label {
  flex: 1 1 12rem;
}
.add .admin-input {
  width: 100%;
}
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}
@media (max-width: 56rem) {
  .cols {
    grid-template-columns: 1fr;
  }
}
</style>
