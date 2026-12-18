import { useCallback, useEffect, useState } from 'react'
import { api } from './api'

/** Fetch helper with loading/error/refetch. Re-fetches when `path` changes. */
export function useApi<T = any>(path: string | null) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(!!path)
  const [tick, setTick] = useState(0)
  useEffect(() => {
    if (!path) return
    const ac = new AbortController()
    setLoading(true); setError(null)
    api<T>(path, { signal: ac.signal }).then(setData).catch((e) => { if (e.name !== 'AbortError') setError(e.message) }).finally(() => setLoading(false))
    return () => ac.abort()
  }, [path, tick])
  const refetch = useCallback(() => setTick((t) => t + 1), [])
  return { data, error, loading, refetch, setData }
}
