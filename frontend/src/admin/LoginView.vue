<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ApiError } from '@/api/client'
import { useAuthStore } from '@/stores/auth'
import { HOME_PATH, safeRedirect } from './guard'
import './admin.css'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const email = ref('')
const password = ref('')
const sending = ref(false)
const error = ref('')

async function submit() {
  if (sending.value) return
  sending.value = true
  error.value = ''
  try {
    await auth.login(email.value.trim(), password.value)
    await router.replace(safeRedirect(route.query.redirect) ?? HOME_PATH)
  } catch (e) {
    error.value =
      e instanceof ApiError
        ? e.detail
        : 'Connexion impossible. Réessayez dans un instant.'
    password.value = ''
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <div class="login">
    <form class="card" novalidate @submit.prevent="submit">
      <p class="brand">Au Pain de Dunkerque</p>
      <h1>Espace boulanger</h1>
      <div class="field">
        <label for="login-email">Adresse e-mail</label>
        <input
          id="login-email"
          v-model="email"
          type="email"
          name="email"
          autocomplete="username"
          required
        />
      </div>
      <div class="field">
        <label for="login-password">Mot de passe</label>
        <input
          id="login-password"
          v-model="password"
          type="password"
          name="password"
          autocomplete="current-password"
          required
        />
      </div>
      <div role="alert">
        <p v-if="error" class="admin-error">{{ error }}</p>
      </div>
      <button type="submit" class="admin-btn" :disabled="sending">
        {{ sending ? 'Connexion…' : 'Se connecter' }}
      </button>
      <RouterLink to="/" class="back">Retour au site</RouterLink>
    </form>
  </div>
</template>

<style scoped>
.login {
  display: grid;
  min-height: 100svh;
  place-items: center;
  padding: var(--space-5) var(--space-4);
}
.card {
  display: grid;
  gap: var(--space-4);
  width: min(100%, 24rem);
  padding: var(--space-6) var(--space-5);
  border: 1px solid var(--green);
  border-radius: var(--radius);
  background: color-mix(in srgb, #fff 45%, var(--cream));
}
.brand {
  margin: 0;
  font-variant-caps: all-small-caps;
  letter-spacing: 0.14em;
}
h1 {
  font-size: var(--text-xl);
}
.field {
  display: grid;
  gap: var(--space-1);
}
label {
  font-size: var(--text-sm);
  font-weight: 600;
}
input {
  min-height: var(--tap);
  padding: 0 var(--space-3);
  border: 1px solid var(--green);
  border-radius: var(--radius);
  background: #fff;
}
.back {
  justify-self: center;
  font-size: var(--text-sm);
}
</style>
