import { defineStore } from 'pinia'
import { api } from '@/api/client'

interface Me {
  email: string
}

// Only the e-mail is kept; the session itself lives in an HttpOnly cookie.
export const useAuthStore = defineStore('auth', {
  state: () => ({ email: null as string | null }),
  actions: {
    /** True when the cookie holds a valid session. Any failure counts as logged out. */
    async check(): Promise<boolean> {
      try {
        const me = await api.get<Me>('/auth/me')
        this.email = me.email
        return true
      } catch {
        this.email = null
        return false
      }
    },

    async login(email: string, password: string): Promise<void> {
      await api.send('POST', '/auth/login', { email, password })
      const me = await api.get<Me>('/auth/me')
      this.email = me.email
    },

    /** Throws when the server could not end the session: the cookie may still be valid. */
    async logout(): Promise<void> {
      await api.send('POST', '/auth/logout')
      this.email = null
    },
  },
})
