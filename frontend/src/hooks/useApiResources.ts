import { useCallback, useEffect, useState } from 'react'
import { api, ApiError } from '../api'
import type {
  GlossaryResponse,
  HealthResponse,
  Meta,
  TermDetail,
} from '../types'

export function messageFor(error: unknown): string {
  if (error instanceof ApiError) return error.message
  if (error instanceof Error) return error.message
  return 'The local Wordbank service could not complete the request.'
}

interface Resource<T> {
  data: T | null
  loading: boolean
  error: string | null
  errorStatus: number | null
  reload: () => void
}

function useResource<T>(
  loader: (signal: AbortSignal) => Promise<T>,
  deps: unknown[],
): Resource<T> {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [errorStatus, setErrorStatus] = useState<number | null>(null)
  const [reloadToken, setReloadToken] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    let active = true
    setLoading(true)
    setError(null)
    setErrorStatus(null)
    loader(controller.signal)
      .then((payload) => {
        if (!active) return
        setData(payload)
      })
      .catch((cause: unknown) => {
        if (!active || controller.signal.aborted) return
        setError(messageFor(cause))
        setErrorStatus(cause instanceof ApiError ? cause.status : null)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
      controller.abort()
    }
    // The caller owns the dependency list for this small local API.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, reloadToken])

  const reload = useCallback(() => setReloadToken((value) => value + 1), [])
  return { data, loading, error, errorStatus, reload }
}

export function useHealth(): Resource<HealthResponse> {
  return useResource<HealthResponse>((signal) => api.health(signal), [])
}

export function useMeta(): Resource<Meta> {
  return useResource<Meta>((signal) => api.meta(signal), [])
}

export function useGlossary(level?: string): Resource<GlossaryResponse> {
  return useResource<GlossaryResponse>(
    (signal) => api.glossary(level, signal),
    [level ?? ''],
  )
}

export function useTerm(termId: string, level?: string): Resource<TermDetail> {
  return useResource<TermDetail>(
    (signal) => api.term(termId, level, signal),
    [termId, level ?? ''],
  )
}
