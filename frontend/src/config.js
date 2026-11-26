const STORAGE_KEY = 'forensiq-api-url'

function sanitizeUrl(value) {
  const trimmed = (value || '').trim().replace(/\/+$/, '')
  if (!trimmed) return ''
  if (/^https?:\/\//i.test(trimmed)) return trimmed
  return ''
}

export function getApiBaseUrl() {
  if (typeof window !== 'undefined') {
    const params = new URLSearchParams(window.location.search)
    const fromQuery = sanitizeUrl(params.get('api'))
    if (fromQuery) {
      try {
        localStorage.setItem(STORAGE_KEY, fromQuery)
      } catch {
        // ignore storage errors
      }
      return fromQuery
    }
    try {
      const stored = sanitizeUrl(localStorage.getItem(STORAGE_KEY))
      if (stored) return stored
    } catch {
      // ignore storage errors
    }
  }

  const fromEnv = sanitizeUrl(import.meta.env.VITE_API_BASE_URL)
  if (fromEnv) return fromEnv

  if (typeof window !== 'undefined') {
    return `${window.location.protocol}//${window.location.hostname}:8000`
  }
  return ''
}

export function setApiBaseUrl(value) {
  if (typeof window === 'undefined') return ''
  const cleaned = sanitizeUrl(value)
  try {
    if (cleaned) {
      localStorage.setItem(STORAGE_KEY, cleaned)
    } else {
      localStorage.removeItem(STORAGE_KEY)
    }
  } catch {
    // ignore storage errors
  }
  window.dispatchEvent(new Event('forensiq-api-changed'))
  return getApiBaseUrl()
}
