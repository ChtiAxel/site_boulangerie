import { reactive } from 'vue'
import { api } from '@/api/client'

interface Me {
  email: string
}

// Only the e-mail is kept; the session itself lives in an HttpOnly cookie.
const store = reactive({
  email: null as string | null,

  /** True when the cookie holds a valid session. Any failure counts as logged out. */
  async check(): Promise<boolean> {
    try {
      const me = await api.get<Me>('/auth/me')
      store.email = me.email
      return true
    } catch {
      store.email = null
      return false
    }
  },

  async login(email: string, password: string): Promise<void> {
    await api.send('POST', '/auth/login', { email, password })
    const me = await api.get<Me>('/auth/me')
    store.email = me.email
  },

  async logout(): Promise<void> {
    try {
      await api.send('POST', '/auth/logout')
    } catch {
      // The cookie may outlive a failed call; the baker is logged out locally anyway.
    } finally {
      store.email = null
    }
  },
})

export function useAuthStore() {
  return store
}
