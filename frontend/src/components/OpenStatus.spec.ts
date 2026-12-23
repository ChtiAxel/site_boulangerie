// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, api } from '@/api/client'
import type { Status } from '@/api/types'
import OpenStatus from './OpenStatus.vue'

const openStatus: Status = {
  is_open: true,
  closes_at: '2026-06-15T19:30:00+02:00',
  next_opening: null,
  today: {
    date: '2026-06-15',
    slots: [{ opens: '07:00', closes: '19:30' }],
    label: null,
  },
}

describe('OpenStatus', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })
  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('shows the open label and the open dot', async () => {
    vi.spyOn(api, 'get').mockResolvedValue(openStatus)
    const w = mount(OpenStatus)
    await flushPromises()
    expect(w.find('.long').text()).toBe('Ouvert — ferme à 19h30')
    expect(w.find('.short').text()).toBe('Ouvert')
    expect(w.find('.short').attributes('aria-hidden')).toBe('true')
    expect(w.find('.dot').classes()).toContain('is-open')
    expect(w.attributes('aria-live')).toBe('polite')
  })

  it('refreshes every 60 s and stops on unmount', async () => {
    const get = vi.spyOn(api, 'get').mockResolvedValue(openStatus)
    const w = mount(OpenStatus)
    await flushPromises()
    expect(get).toHaveBeenCalledTimes(1)
    await vi.advanceTimersByTimeAsync(60_000)
    expect(get).toHaveBeenCalledTimes(2)
    w.unmount()
    await vi.advanceTimersByTimeAsync(120_000)
    expect(get).toHaveBeenCalledTimes(2)
  })

  it('renders nothing on API error', async () => {
    vi.spyOn(api, 'get').mockRejectedValue(new ApiError(0, 'x'))
    const w = mount(OpenStatus)
    await flushPromises()
    expect(w.text()).toBe('')
    expect(w.find('.dot').exists()).toBe(false)
  })
})
