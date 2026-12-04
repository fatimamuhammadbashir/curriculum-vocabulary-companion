import { describe, expect, it, vi } from 'vitest'
import { api, ApiError } from './api'

function response(body: unknown, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => JSON.stringify(body),
  } as Response
}

describe('Wordbank API client', () => {
  it('passes the lookup query, level and original path header', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      response({ status: 'found', term: 'algorithm', definition: {} }),
    )
    vi.stubGlobal('fetch', fetchMock)

    await api.lookup('algorithm', 'beginner')

    expect(fetchMock).toHaveBeenCalledWith(
      '/api/lookup?q=algorithm&level=beginner',
      expect.objectContaining({
        headers: expect.objectContaining({
          'X-Original-Path': '/api/lookup?q=algorithm&level=beginner',
        }),
      }),
    )
  })

  it('posts feedback and encodes a term id', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(response({ status: 'stored', feedback: {}, feedback_records: 1 }, 201))
      .mockResolvedValueOnce(response({ term_id: 'T 1/unsafe' }))
    vi.stubGlobal('fetch', fetchMock)

    await api.feedback({ term: 'algorithm', rating: 'helpful', level: 'beginner' })
    await api.term('T 1/unsafe', 'beginner')

    const [feedbackUrl, feedbackInit] = fetchMock.mock.calls[0] as [
      string,
      RequestInit,
    ]
    expect(feedbackUrl).toBe('/api/feedback')
    expect(feedbackInit.method).toBe('POST')
    expect(feedbackInit.headers).toMatchObject({
      'X-Original-Path': '/api/feedback',
    })
    expect(fetchMock.mock.calls[1][0]).toBe(
      '/api/terms/T%201%2Funsafe?level=beginner',
    )
  })

  it('surfaces a not-found API error', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        response(
          {
            error: {
              type: 'not_found',
              message: 'Term not found.',
              field: 'term',
            },
          },
          404,
        ),
      ),
    )

    await expect(api.term('missing')).rejects.toMatchObject({
      name: 'ApiError',
      type: 'not_found',
      status: 404,
    } satisfies Partial<ApiError>)
  })
})
