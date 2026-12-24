<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { LOGIN_PATH } from './guard'
import './admin.css'

const auth = useAuthStore()
const router = useRouter()
const leaving = ref(false)
const logoutError = ref('')

async function logout() {
  leaving.value = true
  logoutError.value = ''
  try {
    await auth.logout()
    await router.push(LOGIN_PATH)
  } catch {
    logoutError.value =
      'La déconnexion a échoué. Vérifiez votre connexion puis réessayez.'
  } finally {
    leaving.value = false
  }
}
</script>

<template>
  <div class="admin-shell">
    <header class="admin-header">
      <p class="brand">Espace boulanger</p>
      <nav aria-label="Espace boulanger">
        <RouterLink to="/admin/produits">Produits</RouterLink>
        <RouterLink to="/admin/categories">Catégories et étiquettes</RouterLink>
        <RouterLink to="/admin/horaires">Horaires</RouterLink>
        <RouterLink to="/admin/exceptions">Exceptions</RouterLink>
      </nav>
      <div class="side">
        <RouterLink to="/" class="plain">Voir le site</RouterLink>
        <button type="button" class="plain" :disabled="leaving" @click="logout">
          Se déconnecter
        </button>
      </div>
    </header>
    <div role="alert" class="logout-msg">
      <p v-if="logoutError" class="admin-error">{{ logoutError }}</p>
    </div>
    <div class="admin-body">
      <RouterView />
    </div>
  </div>
</template>

<style scoped>
.admin-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2) var(--space-5);
  padding: var(--space-2) var(--space-4);
  background: var(--green);
  color: var(--cream);
}
.brand {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-lg);
  color: var(--gold);
}
nav {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1);
}
nav a,
.plain {
  display: inline-flex;
  align-items: center;
  min-height: var(--tap);
  padding: 0 var(--space-3);
  border: 0;
  border-bottom: 2px solid transparent;
  background: none;
  color: inherit;
  font-size: var(--text-sm);
  text-decoration: none;
  cursor: pointer;
}
nav a:hover,
.plain:hover {
  border-bottom-color: color-mix(in srgb, var(--cream) 50%, transparent);
}
nav a.router-link-active {
  border-bottom-color: var(--gold);
  font-weight: 600;
}
.side {
  display: flex;
  flex-wrap: wrap;
  margin-left: auto;
}
.plain:disabled {
  opacity: 0.6;
}
@media (max-width: 48rem) {
  .side {
    margin-left: 0;
  }
}
</style>
