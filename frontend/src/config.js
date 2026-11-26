const rawBaseUrl = import.meta.env.VITE_API_BASE_URL

export const API_BASE_URL = (
  rawBaseUrl ||
  (typeof window !== 'undefined'
    ? `${window.location.protocol}//${window.location.hostname}:8000`
    : '')
).replace(/\/+$/, '')
