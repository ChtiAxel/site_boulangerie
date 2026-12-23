<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ApiError, api } from '@/api/client'
import type {
  Allergen,
  CategoryAdmin,
  Photo,
  ProductAdmin,
  ProductPayload,
  TagAdmin,
} from '@/api/types'
import ProductPhoto from '@/components/ProductPhoto.vue'
import { eurosInput, parseEuros } from '@/lib/format'
import { flash, useUnauthorizedRedirect } from './session'

const route = useRoute()
const router = useRouter()
const unauthorized = useUnauthorizedRedirect()

const categories = ref<CategoryAdmin[]>([])
const tags = ref<TagAdmin[]>([])
const allergens = ref<Allergen[]>([])

const loading = ref(true)
const loadError = ref('')
const productId = ref<number | null>(null)
const currentPhoto = ref<Photo | null>(null)

const form = reactive({
  name: '',
  category_id: 0,
  price: '',
  portion: '',
  description: '',
  ingredients: '',
  tag_ids: [] as number[],
  allergen_codes: [] as string[],
  featured: false,
  published: true,
  credit: '',
})
const file = ref<File | null>(null)
const previewUrl = ref('')

const saving = ref(false)
const error = ref('')
const nameError = ref('')
const priceError = ref('')
const categoryError = ref('')
const photoError = ref('')
const notice = ref('')

const heading = computed(() =>
  productId.value ? `Modifier « ${form.name || 'produit'} »` : 'Nouveau produit',
)

function fill(p: ProductAdmin) {
  productId.value = p.id
  form.name = p.name
  form.category_id = p.category_id
  form.price = eurosInput(p.price_cents)
  form.portion = p.portion
  form.description = p.description
  form.ingredients = p.ingredients
  form.tag_ids = [...p.tag_ids]
  form.allergen_codes = p.allergens.map((a) => a.code)
  form.featured = p.featured
  form.published = p.published
  form.credit = p.photo?.credit ?? ''
  currentPhoto.value = p.photo
}

function detail(e: unknown): string {
  return e instanceof ApiError
    ? e.detail
    : 'Une erreur est survenue. Réessayez dans un instant.'
}

onMounted(async () => {
  try {
    const [c, t, a] = await Promise.all([
      api.get<CategoryAdmin[]>('/admin/categories'),
      api.get<TagAdmin[]>('/admin/tags'),
      api.get<Allergen[]>('/allergens'),
    ])
    categories.value = c
    tags.value = t
    allergens.value = a
    const id = String(route.params.id)
    if (id === 'nouveau') {
      form.category_id = c[0]?.id ?? 0
    } else {
      const all = await api.get<ProductAdmin[]>('/admin/products')
      const found = all.find((p) => String(p.id) === id)
      if (found) fill(found)
      else loadError.value = 'Ce produit n’existe plus.'
    }
  } catch (e) {
    if (!unauthorized(e)) loadError.value = detail(e)
  } finally {
    loading.value = false
  }
})

function dropPreview() {
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
  previewUrl.value = ''
}
onBeforeUnmount(dropPreview)

function onFile(e: Event) {
  const picked = (e.target as HTMLInputElement).files?.[0] ?? null
  dropPreview()
  photoError.value = ''
  file.value = picked
  if (picked) previewUrl.value = URL.createObjectURL(picked)
}

function validate(): ProductPayload | null {
  nameError.value = form.name.trim() ? '' : 'Le nom est obligatoire.'
  const cents = parseEuros(form.price)
  priceError.value = cents ? '' : 'Indiquez un prix supérieur à 0, par exemple 1,30.'
  categoryError.value = form.category_id ? '' : 'Choisissez une catégorie.'
  if (nameError.value || priceError.value || categoryError.value || !cents) return null
  return {
    name: form.name.trim(),
    description: form.description,
    price_cents: cents,
    portion: form.portion.trim(),
    ingredients: form.ingredients,
    category_id: form.category_id,
    tag_ids: form.tag_ids,
    allergen_codes: allergens.value
      .map((a) => a.code)
      .filter((c) => form.allergen_codes.includes(c)),
    featured: form.featured,
    published: form.published,
  }
}

async function submit() {
  if (saving.value) return
  error.value = ''
  photoError.value = ''
  notice.value = ''
  const payload = validate()
  if (!payload) return
  saving.value = true
  try {
    let saved: ProductAdmin
    try {
      saved = productId.value
        ? await api.send<ProductAdmin>(
            'PUT',
            `/admin/products/${productId.value}`,
            payload,
          )
        : await api.send<ProductAdmin>('POST', '/admin/products', payload)
    } catch (e) {
      if (!unauthorized(e)) error.value = detail(e)
      return
    }
    const created = !productId.value
    productId.value = saved.id
    if (created) {
      // A reload or a retry now edits this product instead of duplicating it.
      await router.replace(`/admin/produits/${saved.id}`)
    }
    if (file.value) {
      const body = new FormData()
      body.append('file', file.value)
      if (form.credit.trim()) body.append('credit', form.credit.trim())
      try {
        saved = await api.upload<ProductAdmin>(`/admin/products/${saved.id}/photo`, body)
        currentPhoto.value = saved.photo
      } catch (e) {
        if (!unauthorized(e)) {
          photoError.value = detail(e)
          notice.value = 'Le produit est enregistré, mais la photo n’a pas été envoyée.'
        }
        return
      }
    }
    flash.message = `« ${payload.name} » est enregistré.`
    await router.push('/admin/produits')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <section class="admin-page form-page">
    <RouterLink to="/admin/produits" class="back">← Retour aux produits</RouterLink>
    <h1>{{ loading ? 'Produit' : heading }}</h1>

    <p v-if="loading" class="muted">Chargement…</p>
    <p v-else-if="loadError" class="admin-error" role="alert">{{ loadError }}</p>

    <form v-else novalidate @submit.prevent="submit">
      <div role="alert">
        <p v-if="error" class="admin-error">{{ error }}</p>
      </div>
      <div role="status" aria-live="polite">
        <p v-if="notice" class="admin-ok">{{ notice }}</p>
      </div>

      <div class="field wide">
        <label for="name">Nom</label>
        <input
          id="name"
          v-model="form.name"
          type="text"
          maxlength="150"
          required
          :aria-invalid="nameError ? 'true' : undefined"
          aria-describedby="name-error"
        />
        <p id="name-error" class="field-error">{{ nameError }}</p>
      </div>

      <div class="field">
        <label for="category">Catégorie</label>
        <select
          id="category"
          v-model.number="form.category_id"
          required
          :aria-invalid="categoryError ? 'true' : undefined"
          aria-describedby="category-error"
        >
          <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
        </select>
        <p id="category-error" class="field-error">{{ categoryError }}</p>
      </div>

      <div class="field">
        <label for="price">Prix (en euros)</label>
        <input
          id="price"
          v-model="form.price"
          type="text"
          inputmode="decimal"
          autocomplete="off"
          placeholder="1,30"
          required
          :aria-invalid="priceError ? 'true' : undefined"
          aria-describedby="price-error"
        />
        <p id="price-error" class="field-error">{{ priceError }}</p>
      </div>

      <div class="field">
        <label for="portion">Poids ou portion</label>
        <input
          id="portion"
          v-model="form.portion"
          type="text"
          maxlength="60"
          placeholder="400 g, pour 6 personnes…"
        />
      </div>

      <div class="field wide">
        <label for="description">Description</label>
        <textarea id="description" v-model="form.description" rows="4"></textarea>
      </div>

      <div class="field wide">
        <label for="ingredients">Ingrédients</label>
        <textarea id="ingredients" v-model="form.ingredients" rows="3"></textarea>
      </div>

      <fieldset v-if="tags.length" class="wide checks">
        <legend>Étiquettes</legend>
        <label v-for="t in tags" :key="t.id" class="check">
          <input
            v-model="form.tag_ids"
            type="checkbox"
            :name="`tag-${t.id}`"
            :value="t.id"
          />
          {{ t.name }}
        </label>
      </fieldset>

      <fieldset class="wide checks allergens">
        <legend>Allergènes présents</legend>
        <label v-for="a in allergens" :key="a.code" class="check">
          <input
            v-model="form.allergen_codes"
            type="checkbox"
            :name="`allergen-${a.code}`"
            :value="a.code"
          />
          {{ a.name }}
        </label>
      </fieldset>

      <fieldset class="wide checks">
        <legend>Affichage</legend>
        <label class="check">
          <input v-model="form.featured" type="checkbox" name="featured" />
          Mettre en vitrine (page d’accueil)
        </label>
        <label class="check">
          <input v-model="form.published" type="checkbox" name="published" />
          Publié (visible sur le site)
        </label>
      </fieldset>

      <fieldset class="wide photo">
        <legend>Photo</legend>
        <div class="photo-row">
          <div class="frame">
            <img
              v-if="previewUrl"
              class="preview"
              :src="previewUrl"
              alt="Aperçu de la photo choisie"
            />
            <ProductPhoto
              v-else-if="currentPhoto"
              :photo="currentPhoto"
              alt="Photo actuelle du produit"
              sizes="160px"
            />
            <span v-else class="nophoto">Pas de photo</span>
          </div>
          <div class="photo-fields">
            <div class="field">
              <label for="photo">{{
                currentPhoto ? 'Remplacer la photo' : 'Envoyer une photo'
              }}</label>
              <input
                id="photo"
                type="file"
                accept="image/jpeg,image/png,image/webp"
                aria-describedby="photo-hint photo-error"
                :aria-invalid="photoError ? 'true' : undefined"
                @change="onFile"
              />
              <p id="photo-hint" class="hint">JPEG, PNG ou WebP, 5 Mo maximum.</p>
              <div role="alert">
                <p v-if="photoError" id="photo-error" class="field-error">
                  {{ photoError }}
                </p>
              </div>
            </div>
            <div class="field">
              <label for="credit">Crédit photo (facultatif)</label>
              <input
                id="credit"
                v-model="form.credit"
                type="text"
                maxlength="255"
                :disabled="!file"
                aria-describedby="credit-hint"
              />
              <p id="credit-hint" class="hint">
                Le crédit s’enregistre avec une nouvelle photo.
              </p>
            </div>
          </div>
        </div>
      </fieldset>

      <div class="buttons wide">
        <button type="submit" class="admin-btn" :disabled="saving">
          {{ saving ? 'Enregistrement…' : 'Enregistrer' }}
        </button>
        <RouterLink to="/admin/produits" class="admin-btn secondary">Annuler</RouterLink>
      </div>
    </form>
  </section>
</template>

<style scoped>
.form-page {
  max-width: 52rem;
}
.back {
  display: inline-flex;
  align-items: center;
  min-height: var(--tap);
  font-size: var(--text-sm);
}
.muted {
  font-size: var(--text-sm);
}
form {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--space-4) var(--space-4);
  margin-top: var(--space-4);
}
.wide,
form > div[role='alert'],
form > div[role='status'],
form > p {
  grid-column: 1 / -1;
}
.field {
  display: grid;
  align-content: start;
  gap: var(--space-1);
}
label,
legend {
  font-size: var(--text-sm);
  font-weight: 600;
}
input[type='text'],
select,
textarea {
  width: 100%;
  min-height: var(--tap);
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--green);
  border-radius: var(--radius);
  background: #fff;
}
textarea {
  resize: vertical;
}
[aria-invalid='true'] {
  border-color: #8a2b1f;
  border-width: 2px;
}
.field-error {
  min-height: 0;
  margin: 0;
  color: #8a2b1f;
  font-size: var(--text-sm);
  font-weight: 600;
}
.field-error:empty {
  display: none;
}
.hint {
  margin: 0;
  font-size: 0.8125rem;
}
fieldset {
  min-width: 0;
  margin: 0;
  padding: var(--space-3) var(--space-4) var(--space-4);
  border: 1px solid color-mix(in srgb, var(--green) 40%, transparent);
  border-radius: var(--radius);
}
.checks {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1) var(--space-5);
}
.check {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  min-height: var(--tap);
  font-weight: 400;
  cursor: pointer;
}
.check input {
  width: 1.25rem;
  height: 1.25rem;
  accent-color: var(--green);
}
.photo-row {
  display: grid;
  grid-template-columns: 10rem 1fr;
  gap: var(--space-4);
  align-items: start;
}
.frame {
  display: grid;
  width: 10rem;
  height: 10rem;
  overflow: hidden;
  place-items: center;
  border: 1px solid var(--green);
  border-radius: var(--radius);
}
.frame img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.photo-fields {
  display: grid;
  gap: var(--space-3);
}
.buttons {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
}
@media (max-width: 40rem) {
  form {
    grid-template-columns: 1fr;
  }
  .photo-row {
    grid-template-columns: 1fr;
  }
  .buttons .admin-btn {
    flex: 1;
  }
}
</style>
