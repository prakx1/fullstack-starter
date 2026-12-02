// Typed client for the backend. Keep request/response shapes in sync with backend/app/schemas.py.

export type ChatRequest = { message: string }

export type ChatResponse = {
  reply: string
  model: string
  input_tokens: number
  output_tokens: number
  request_id: string
}

export class ApiError extends Error {
  status: number
  requestId: string | null

  constructor(status: number, message: string, requestId: string | null) {
    super(message)
    this.status = status
    this.requestId = requestId
  }
}

export async function sendChat(body: ChatRequest, signal?: AbortSignal): Promise<ChatResponse> {
  const res = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  })
  const requestId = res.headers.get('x-request-id')
  if (!res.ok) {
    const detail = await res
      .json()
      .then((j: { detail?: string }) => j.detail ?? res.statusText)
      .catch(() => res.statusText)
    throw new ApiError(res.status, detail, requestId)
  }
  return (await res.json()) as ChatResponse
}
