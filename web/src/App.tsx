import { useRef, useState } from 'react'
import { ApiError, sendChat, type ChatResponse } from './api'

type Turn = { role: 'user' | 'assistant'; text: string; meta?: string }

export default function App() {
  const [input, setInput] = useState('')
  const [turns, setTurns] = useState<Turn[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const abortRef = useRef<AbortController | null>(null)

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    const message = input.trim()
    if (!message || loading) return

    setTurns((t) => [...t, { role: 'user', text: message }])
    setInput('')
    setError(null)
    setLoading(true)
    const controller = new AbortController()
    abortRef.current = controller

    try {
      const res: ChatResponse = await sendChat({ message }, controller.signal)
      setTurns((t) => [
        ...t,
        {
          role: 'assistant',
          text: res.reply,
          meta: `${res.model} · ${res.input_tokens}→${res.output_tokens} tokens · ${res.request_id}`,
        },
      ])
    } catch (err) {
      if (controller.signal.aborted) {
        setError('Cancelled.')
      } else if (err instanceof ApiError) {
        setError(`${err.message} (status ${err.status}, request ${err.requestId ?? 'n/a'})`)
      } else {
        setError('Network error. Is the backend running on :8000?')
      }
    } finally {
      setLoading(false)
      abortRef.current = null
    }
  }

  return (
    <main className="app">
      <h1>GenAI starter</h1>
      <section className="turns" aria-live="polite">
        {turns.length === 0 && <p className="empty">Ask something to check the full stack works.</p>}
        {turns.map((t, i) => (
          <div key={i} className={`turn ${t.role}`}>
            <p>{t.text}</p>
            {t.meta && <small>{t.meta}</small>}
          </div>
        ))}
        {loading && <p className="loading">Thinking…</p>}
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </section>
      <form onSubmit={onSubmit} className="composer">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type a message"
          aria-label="Message"
          maxLength={4000}
        />
        {loading ? (
          <button type="button" onClick={() => abortRef.current?.abort()}>
            Cancel
          </button>
        ) : (
          <button type="submit" disabled={!input.trim()}>
            Send
          </button>
        )}
      </form>
    </main>
  )
}
