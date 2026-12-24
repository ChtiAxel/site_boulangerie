import { reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ApiError } from '@/api/client'
import { LOGIN_PATH } from './guard'
import { useAuthStore } from '@/stores/auth'

/** One-shot success message handed from a form to the list that follows it. */
export const flash = reactive({ message: '' })

/** Returns a handler: on a 401 it sends the baker back to the login and answers true. */
export function useUnauthorizedRedirect() {
  const router = useRouter()
  const route = useRoute()
  return (e: unknown): boolean => {
    if (!(e instanceof ApiError) || e.status !== 401) return false
    useAuthStore().email = null
    void router.push({ path: LOGIN_PATH, query: { redirect: route.fullPath } })
    return true
  }
}
