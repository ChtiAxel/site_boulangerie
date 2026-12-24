import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { useAuthStore } from '@/stores/auth'
import { adminGuard, safeRedirect } from './guard'

const to = (path: string, fullPath = path) => ({ path, fullPath }) as never

describe('safeRedirect', () => {
  it('keeps admin paths only', () => {
    expect(safeRedirect('/admin/produits')).toBe('/admin/produits')
    expect(safeRedirect('/admin')).toBe('/admin')
    expect(safeRedirect('/admin/produits?x=1')).toBe('/admin/produits?x=1')
  })
  it('rejects everything else', () => {
    for (const bad of [
      '//evil.example',
      'https://evil.example',
      '/produits',
      '/adminx',
      '',
      undefined,
      ['/admin'],
      '/\\admin',
    ])
      expect(safeRedirect(bad as never)).toBeNull()
  })
})

describe('adminGuard', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
    setActivePinia(createPinia())
  })

  it('ignores public routes without calling the API', async () => {
    const check = vi.spyOn(useAuthStore(), 'check')
    expect(await adminGuard(to('/produits'))).toBe(true)
    expect(check).not.toHaveBeenCalled()
  })

  it('treats /adminx as a public path', async () => {
    const check = vi.spyOn(useAuthStore(), 'check')
    expect(await adminGuard(to('/adminx'))).toBe(true)
    expect(check).not.toHaveBeenCalled()
  })

  it('sends an anonymous visitor to the login with a redirect', async () => {
    vi.spyOn(useAuthStore(), 'check').mockResolvedValue(false)
    expect(await adminGuard(to('/admin/produits', '/admin/produits?a=1'))).toEqual({
      path: '/admin/connexion',
      query: { redirect: '/admin/produits?a=1' },
    })
  })

  it('lets a logged-in baker through', async () => {
    vi.spyOn(useAuthStore(), 'check').mockResolvedValue(true)
    expect(await adminGuard(to('/admin/produits'))).toBe(true)
  })

  it('skips the login page for a logged-in baker', async () => {
    vi.spyOn(useAuthStore(), 'check').mockResolvedValue(true)
    expect(await adminGuard(to('/admin/connexion'))).toEqual({ path: '/admin/produits' })
  })

  it('shows the login page to an anonymous visitor', async () => {
    vi.spyOn(useAuthStore(), 'check').mockResolvedValue(false)
    expect(await adminGuard(to('/admin/connexion'))).toBe(true)
  })
})
