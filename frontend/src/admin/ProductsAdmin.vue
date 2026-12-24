<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import { ApiError, api } from '@/api/client'
import type { CategoryAdmin, ProductAdmin } from '@/api/types'
import ProductPhoto from '@/components/ProductPhoto.vue'
import { formatPrice } from '@/lib/format'
import { flash, useUnauthorizedRedirect } from './session'

const products = ref<ProductAdmin[]>([])
const categories = ref<CategoryAdmin[]>([])
const loading = ref(true)
const failed = ref(false)
const error = ref('')
const status = ref('')
const pending = new Set<number>()
let saving = false

const root = ref<HTMLElement | null>(null)
const title = ref<HTMLElement | null>(null)
const dialog = ref<HTMLDialogElement | null>(null)
const toDelete = ref<ProductAdmin | null>(null)
const deleting = ref(false)
let trigger: HTMLElement | null = null

const unauthorized = useUnauthorizedRedirect()

const groups = computed(() =>
  categories.value.map((c) => ({
    category: c,
    items: products.value.filter((p) => p.category_id === c.id),
  })),
)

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
    const [p, c] = await Promise.all([
      api.get<ProductAdmin[]>('/admin/products'),
      api.get<CategoryAdmin[]>('/admin/categories'),
    ])
    products.value = p
    categories.value = c
  } catch (e) {
    failed.value = true
    fail(e)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  if (flash.message) {
    status.value = flash.message
    flash.message = ''
  }
  void load()
})

async function toggleSoldOut(p: ProductAdmin) {
  if (pending.has(p.id)) return
  const next = !p.sold_out
  error.value = ''
  p.sold_out = next // optimistic
  pending.add(p.id)
  try {
    const updated = await api.send<ProductAdmin>(
      'PUT',
      `/admin/products/${p.id}/sold-out`,
      {
        sold_out: next,
      },
    )
    p.sold_out = updated.sold_out
    status.value = p.sold_out
      ? `« ${p.name} » est marqué épuisé aujourd’hui.`
      : `« ${p.name} » est de nouveau disponible.`
  } catch (e) {
    p.sold_out = !next
    fail(e)
  } finally {
    pending.delete(p.id)
  }
}

async function move(p: ProductAdmin, dir: -1 | 1) {
  if (saving) return
  const ids = products.value
    .filter((x) => x.category_id === p.category_id)
    .map((x) => x.id)
  const i = ids.indexOf(p.id)
  const j = i + dir
  if (j < 0 || j >= ids.length) return
  const before = products.value
  const a = before.findIndex((x) => x.id === ids[i])
  const b = before.findIndex((x) => x.id === ids[j])
  const after = [...before]
  ;[after[a], after[b]] = [after[b], after[a]]
  products.value = after
  ;[ids[i], ids[j]] = [ids[j], ids[i]]
  error.value = ''
  saving = true
  await nextTick()
  refocus(p.id, dir)
  try {
    await api.send('PUT', '/admin/products/order', {
      category_id: p.category_id,
      product_ids: ids,
    })
    status.value = `« ${p.name} » est maintenant en position ${j + 1} sur ${ids.length}.`
  } catch (e) {
    products.value = before
    await nextTick()
    refocus(p.id, dir === 1 ? -1 : 1)
    fail(e)
  } finally {
    saving = false
  }
}

// Keep keyboard focus on the arrow just used, or on its twin at the end of the list.
function refocus(id: number, dir: -1 | 1) {
  const same = root.value?.querySelector<HTMLButtonElement>(`[data-move="${id}:${dir}"]`)
  const other = root.value?.querySelector<HTMLButtonElement>(
    `[data-move="${id}:${-dir}"]`,
  )
  ;(same && !same.disabled ? same : other)?.focus()
}

function isFirst(p: ProductAdmin) {
  return products.value.find((x) => x.category_id === p.category_id)?.id === p.id
}
function isLast(p: ProductAdmin) {
  const same = products.value.filter((x) => x.category_id === p.category_id)
  return same[same.length - 1]?.id === p.id
}

function askDelete(p: ProductAdmin, e: Event) {
  trigger = e.currentTarget as HTMLElement
  toDelete.value = p
  const d = dialog.value
  if (!d) return
  if (typeof d.showModal === 'function') d.showModal()
  else d.setAttribute('open', '')
  void nextTick(() => d.querySelector<HTMLElement>('[data-cancel]')?.focus())
}

function closeDialog() {
  const d = dialog.value
  if (!d) return
  if (typeof d.close === 'function') d.close()
  else d.removeAttribute('open')
  onDialogClosed()
}

// Fired by Escape and by close(): focus goes back to the button that opened the dialog.
function onDialogClosed() {
  if (trigger?.isConnected) trigger.focus()
  trigger = null
}

async function confirmDelete() {
  const p = toDelete.value
  if (!p || deleting.value) return
  deleting.value = true
  try {
    await api.send('DELETE', `/admin/products/${p.id}`)
    products.value = products.value.filter((x) => x.id !== p.id)
    trigger = null // the row is gone
    status.value = `« ${p.name} » est supprimé.`
    closeDialog()
    title.value?.focus()
  } catch (e) {
    closeDialog()
    fail(e)
    await load()
  } finally {
    deleting.value = false
  }
}
</script>

<template>
  <section ref="root" class="admin-page">
    <header class="head">
      <h1 ref="title" tabindex="-1">Produits</h1>
      <RouterLink to="/admin/produits/nouveau" class="admin-btn"
        >Nouveau produit</RouterLink
      >
    </header>

    <div role="alert">
      <p v-if="error" class="admin-error">{{ error }}</p>
    </div>
    <div role="status" aria-live="polite">
      <p v-if="status" class="admin-ok">{{ status }}</p>
    </div>

    <p v-if="loading" class="muted">Chargement des produits…</p>
    <p v-else-if="failed">
      <button type="button" class="admin-btn secondary retry" @click="load">
        Réessayer
      </button>
    </p>

    <template v-else>
      <section v-for="g in groups" :key="g.category.id" class="group">
        <h2 :id="`cat-${g.category.id}`">{{ g.category.name }}</h2>
        <p v-if="!g.items.length" class="muted">Aucun produit dans cette catégorie.</p>
        <table v-else :aria-labelledby="`cat-${g.category.id}`">
          <thead>
            <tr>
              <th scope="col" class="c-photo">Photo</th>
              <th scope="col">Produit</th>
              <th scope="col" class="c-price">Prix</th>
              <th scope="col" class="c-badges">Statut</th>
              <th scope="col" class="c-sold">Épuisé aujourd’hui</th>
              <th scope="col" class="c-order">Ordre</th>
              <th scope="col" class="c-actions-h">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in g.items" :key="p.id" :class="{ draft: !p.published }">
              <td class="c-photo">
                <span class="thumb">
                  <ProductPhoto v-if="p.photo" :photo="p.photo" alt="" sizes="64px" />
                  <span v-else class="nophoto">Pas de photo</span>
                </span>
              </td>
              <td class="c-name">
                <strong>{{ p.name }}</strong>
                <span v-if="p.portion" class="muted">{{ p.portion }}</span>
              </td>
              <td class="c-price">{{ formatPrice(p.price_cents) }}</td>
              <td class="c-badges">
                <span class="badge" :class="p.published ? 'on' : 'off'">{{
                  p.published ? 'Publié' : 'Brouillon'
                }}</span>
                <span v-if="p.featured" class="badge star">Vedette</span>
              </td>
              <td class="c-sold">
                <button
                  type="button"
                  role="switch"
                  class="switch"
                  :class="{ sold: p.sold_out }"
                  :aria-checked="p.sold_out"
                  :aria-label="`Épuisé aujourd’hui : ${p.name}`"
                  @click="toggleSoldOut(p)"
                >
                  {{ p.sold_out ? 'Épuisé' : 'Disponible' }}
                </button>
              </td>
              <td class="c-order">
                <button
                  type="button"
                  class="icon"
                  :data-move="`${p.id}:-1`"
                  :aria-label="`Monter ${p.name}`"
                  :disabled="isFirst(p)"
                  @click="move(p, -1)"
                >
                  <span aria-hidden="true">↑</span>
                </button>
                <button
                  type="button"
                  class="icon"
                  :data-move="`${p.id}:1`"
                  :aria-label="`Descendre ${p.name}`"
                  :disabled="isLast(p)"
                  @click="move(p, 1)"
                >
                  <span aria-hidden="true">↓</span>
                </button>
              </td>
              <td class="c-actions">
                <div class="actions-wrap">
                  <RouterLink
                    :to="`/admin/produits/${p.id}`"
                    class="admin-btn secondary"
                    :aria-label="`Modifier ${p.name}`"
                    >Modifier</RouterLink
                  >
                  <button
                    type="button"
                    class="admin-btn danger secondary"
                    :aria-label="`Supprimer ${p.name}`"
                    @click="askDelete(p, $event)"
                  >
                    Supprimer
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </section>
    </template>

    <dialog ref="dialog" aria-labelledby="del-title" @close="onDialogClosed">
      <form method="dialog" @submit.prevent>
        <h3 id="del-title">Supprimer ce produit ?</h3>
        <p v-if="toDelete">
          « {{ toDelete.name }} » sera supprimé du site avec sa photo. Cette action est
          définitive.
        </p>
        <div class="actions">
          <button type="button" class="admin-btn" data-cancel @click="closeDialog">
            Annuler
          </button>
          <button
            type="button"
            class="admin-btn danger"
            data-confirm
            :disabled="deleting"
            @click="confirmDelete"
          >
            Supprimer
          </button>
        </div>
      </form>
    </dialog>
  </section>
</template>

<style scoped>
.head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
}
h1:focus {
  outline: none;
}
.muted {
  color: color-mix(in srgb, var(--green) 70%, var(--cream));
  font-size: var(--text-sm);
}
[role='alert'] p,
[role='status'] p {
  margin-bottom: var(--space-3);
}
.group {
  margin-top: var(--space-6);
}
.group h2 {
  margin-bottom: var(--space-2);
  padding-bottom: var(--space-1);
  border-bottom: 1px solid var(--gold);
  font-size: var(--text-lg);
}
table {
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
  font-size: var(--text-sm);
}
th.c-photo {
  width: 4.75rem;
}
th.c-price {
  width: 6rem;
}
th.c-badges {
  width: 11rem;
}
th.c-sold {
  width: 10rem;
}
th.c-order {
  width: 6.5rem;
}
th.c-actions-h {
  width: 15rem;
}
th {
  padding: var(--space-2);
  font-family: var(--font-text);
  text-align: left;
  font-size: 0.8125rem;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
td {
  padding: var(--space-2);
  border-top: 1px solid color-mix(in srgb, var(--green) 18%, transparent);
  vertical-align: middle;
}
tbody tr:hover {
  background: color-mix(in srgb, #fff 35%, transparent);
}
tr.draft .c-name,
tr.draft .c-photo {
  opacity: 0.7;
}
.thumb {
  display: block;
  width: 3.5rem;
  height: 3.5rem;
  overflow: hidden;
  border: 1px solid color-mix(in srgb, var(--green) 40%, transparent);
  border-radius: var(--radius);
}
.nophoto {
  display: grid;
  height: 100%;
  place-items: center;
  padding: 2px;
  font-size: 0.6875rem;
  line-height: 1.1;
  text-align: center;
}
.c-name strong {
  display: block;
  font-size: var(--text-base);
}
td.c-price {
  white-space: nowrap;
  font-family: var(--font-display);
  font-size: var(--text-base);
}
.badge {
  display: inline-block;
  margin: 0 var(--space-1) var(--space-1) 0;
  padding: 1px var(--space-2);
  border: 1px solid var(--green);
  border-radius: 999px;
  font-size: 0.8125rem;
  white-space: nowrap;
}
.badge.on {
  background: color-mix(in srgb, var(--available) 55%, var(--cream));
}
.badge.off {
  border-style: dashed;
}
.badge.star {
  border-color: var(--gold);
  background: color-mix(in srgb, var(--gold) 35%, var(--cream));
}
.switch {
  min-width: 7.5rem;
  min-height: var(--tap);
  padding: 0 var(--space-3);
  border: 1px solid var(--green);
  border-radius: 999px;
  background: transparent;
  font-size: var(--text-sm);
  font-weight: 600;
  cursor: pointer;
}
.switch.sold {
  background: var(--green);
  color: var(--cream);
}
.c-order,
.c-actions {
  white-space: nowrap;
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
.actions-wrap {
  display: flex;
  gap: var(--space-2);
}
.c-actions .admin-btn {
  padding: 0 var(--space-3);
}
dialog {
  width: min(92vw, 26rem);
  padding: var(--space-5);
  border: 2px solid var(--green);
  border-radius: var(--radius);
  background: var(--cream);
  color: var(--green);
}
dialog::backdrop {
  background: color-mix(in srgb, var(--green) 55%, transparent);
}
dialog h3 {
  font-size: var(--text-lg);
}
.actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
  justify-content: flex-end;
  margin-top: var(--space-4);
}

/* Narrow screens: each row becomes a card. */
@media (max-width: 70rem) {
  thead {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip: rect(0 0 0 0);
  }
  table,
  tbody {
    display: block;
  }
  tr {
    display: grid;
    grid-template-columns: 4rem 1fr auto;
    grid-template-areas:
      'photo name price'
      'photo badges badges'
      'sold sold order'
      'actions actions actions';
    gap: var(--space-1) var(--space-3);
    margin-bottom: var(--space-3);
    padding: var(--space-3);
    border: 1px solid color-mix(in srgb, var(--green) 40%, transparent);
    border-radius: var(--radius);
    background: color-mix(in srgb, #fff 35%, var(--cream));
  }
  td {
    display: block;
    padding: 0;
    border: 0;
  }
  .c-photo {
    grid-area: photo;
  }
  .c-name {
    grid-area: name;
  }
  .c-price {
    grid-area: price;
  }
  .c-badges {
    grid-area: badges;
  }
  .c-sold {
    grid-area: sold;
    margin-top: var(--space-2);
  }
  .c-order {
    grid-area: order;
    margin-top: var(--space-2);
    text-align: right;
  }
  .c-actions {
    grid-area: actions;
    margin-top: var(--space-2);
  }
  .c-actions .admin-btn {
    flex: 1;
  }
}
</style>
