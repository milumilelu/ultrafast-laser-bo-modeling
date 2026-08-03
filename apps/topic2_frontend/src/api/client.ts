/** Minimal JSON fetch wrapper shared by all API adapters. */

export class ApiError extends Error {
  readonly status: number
  readonly detail: string

  constructor(status: number, detail: string) {
    super(detail)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

export interface RequestOptions {
  timeoutMs?: number
}

const DEFAULT_TIMEOUT_MS = 60_000

export async function request<T>(
  baseUrl: string,
  method: string,
  path: string,
  body?: unknown,
  options: RequestOptions = {},
): Promise<T> {
  const controller = new AbortController()
  const timer = setTimeout(
    () => controller.abort(),
    options.timeoutMs ?? DEFAULT_TIMEOUT_MS,
  )
  try {
    const response = await fetch(`${baseUrl.replace(/\/+$/, '')}${path}`, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    })
    if (!response.ok) {
      let detail = `${response.status} ${response.statusText}`
      const text = await response.text().catch(() => '')
      if (text) detail = text.slice(0, 400)
      throw new ApiError(response.status, detail)
    }
    if (response.status === 204) return undefined as T
    return (await response.json()) as T
  } catch (error) {
    if (error instanceof ApiError) throw error
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new ApiError(0, '请求超时')
    }
    throw new ApiError(0, error instanceof Error ? error.message : '网络错误')
  } finally {
    clearTimeout(timer)
  }
}

export function buildUrl(baseUrl: string, path: string, params: Record<string, string | number | null | undefined>): string {
  const query = Object.entries(params)
    .filter(([, value]) => value !== undefined && value !== null && value !== '')
    .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`)
    .join('&')
  return query ? `${baseUrl.replace(/\/+$/, '')}${path}?${query}` : `${baseUrl.replace(/\/+$/, '')}${path}`
}
