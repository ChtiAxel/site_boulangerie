import type { RouteLocationNormalized, RouteLocationRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

export const LOGIN_PATH = '/admin/connexion'
export const HOME_PATH = '/admin/produits'

/** A `?redirect=` value is followed only when it stays inside /admin. */
export function safeRedirect(value: unknown): string | null {
  if (typeof value !== 'string') return null
  return /^\/admin(?:$|[/?#])/.test(value) ? value : null
}

export async function adminGuard(
  to: Pick<RouteLocationNormalized, 'path' | 'fullPath'>,
): Promise<true | RouteLocationRaw> {
  if (!/^\/admin(\/|$)/.test(to.path)) return true
  const logged = await useAuthStore().check()
  if (to.path === LOGIN_PATH) return logged ? { path: HOME_PATH } : true
  return logged ? true : { path: LOGIN_PATH, query: { redirect: to.fullPath } }
}
