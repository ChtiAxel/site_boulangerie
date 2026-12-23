import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, api } from '@/api/client'
import { useAuthStore } from './auth'

describe('auth store', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
    useAuthStore().email = null
  })

  it('check() is false on a 401', async () => {
    vi.spyOn(api, 'get').mockRejectedValue(new ApiError(401, 'Non authentifié'))
    const auth = useAuthStore()
    expect(await auth.check()).toBe(false)
    expect(auth.email).toBeNull()
  })

  it('check() stores the e-mail when the session is valid', async () => {
    const get = vi.spyOn(api, 'get').mockResolvedValue({ email: 'a@b.example' } as never)
    const auth = useAuthStore()
    expect(await auth.check()).toBe(true)
    expect(get).toHaveBeenCalledWith('/auth/me')
    expect(auth.email).toBe('a@b.example')
  })

  it('login() posts the credentials then reads the session', async () => {
    const send = vi.spyOn(api, 'send').mockResolvedValue(null as never)
    vi.spyOn(api, 'get').mockResolvedValue({ email: 'a@b.example' } as never)
    const auth = useAuthStore()
    await auth.login('a@b.example', 'secret')
    expect(send).toHaveBeenCalledWith('POST', '/auth/login', {
      email: 'a@b.example',
      password: 'secret',
    })
    expect(auth.email).toBe('a@b.example')
  })

  it('login() lets the API error through and stays logged out', async () => {
    vi.spyOn(api, 'send').mockRejectedValue(new ApiError(401, 'Identifiants incorrects'))
    const auth = useAuthStore()
    await expect(auth.login('a@b.example', 'x')).rejects.toMatchObject({ status: 401 })
    expect(auth.email).toBeNull()
  })

  it('logout() clears the e-mail even if the API fails', async () => {
    vi.spyOn(api, 'send').mockRejectedValue(new ApiError(0, 'réseau'))
    const auth = useAuthStore()
    auth.email = 'a@b.example'
    await auth.logout()
    expect(auth.email).toBeNull()
  })
})
