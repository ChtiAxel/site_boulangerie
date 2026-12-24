export class ApiError extends Error {
  status: number
  detail: string

  constructor(status: number, detail: string) {
    super(detail)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

type Params = Record<string, string | string[]>

function buildUrl(path: string, params?: Params): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params ?? {})) {
    for (const v of Array.isArray(value) ? value : [value]) search.append(key, v)
  }
  const qs = search.toString()
  return qs ? `/api${path}?${qs}` : `/api${path}`
}

function errorDetail(data: unknown): string {
  if (data && typeof data === 'object' && 'detail' in data) {
    const d = (data as { detail: unknown }).detail
    if (typeof d === 'string') return d
    // FastAPI validation errors: [{msg: "..."}]
    if (Array.isArray(d)) {
      return d
        .map((e) => (e && typeof e === 'object' && 'msg' in e ? e.msg : ''))
        .join(' ')
    }
  }
  return 'Une erreur est survenue. Réessayez dans un instant.'
}

async function request<T>(url: string, init: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(url, { ...init, credentials: 'same-origin' })
  } catch {
    throw new ApiError(0, 'Impossible de joindre le serveur. Réessayez dans un instant.')
  }
  let data: unknown = null
  if (res.status !== 204) {
    try {
      data = await res.json()
    } catch {
      data = null
    }
  }
  if (!res.ok) throw new ApiError(res.status, errorDetail(data))
  return data as T
}

export const api = {
  get<T>(path: string, params?: Params): Promise<T> {
    return request<T>(buildUrl(path, params), { method: 'GET' })
  },
  send<T>(method: string, path: string, body?: unknown): Promise<T> {
    return request<T>(buildUrl(path), {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  },
  upload<T>(path: string, form: FormData): Promise<T> {
    return request<T>(buildUrl(path), { method: 'POST', body: form })
  },
}
