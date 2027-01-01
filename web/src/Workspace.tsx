import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { ArrowUp, LoaderCircle, PencilLine } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { Result, type DraftResult } from './Result'

export function DraftWorkspace({ children }: { children: ReactNode }) {
  const [message, setMessage] = useState('')
  const [result, setResult] = useState<DraftResult | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [opening, setOpening] = useState(location.pathname.startsWith('/replies/'))

  useEffect(() => {
    if (!opening) return
    const id = location.pathname.split('/')[2]
    fetch('/api/messages/' + encodeURIComponent(id)).then(async response => {
      if (response.redirected) return window.location.replace('/login')
      if (!response.ok) throw new Error()
      const saved = await response.json()
      setMessage(saved.message)
      setResult(saved)
    }).catch(() => setError('Could not open this reply.')).finally(() => setOpening(false))
  }, [opening])

  async function draft(event: FormEvent) {
    event.preventDefault()
    if (!message.trim() || busy) return
    setBusy(true)
    setError('')
    try {
      const response = await fetch('/api/draft', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message }),
      })
      if (response.redirected || response.status === 401) {
        window.location.replace('/login')
        return
      }
      if (!response.ok) {
        const error = await response.json().catch(() => null)
        setError(error?.detail === 'Unable to write the reply.' ? error.detail :
          error?.detail === 'Message storage unavailable.' ? 'Could not save this draft. Your message is still here.' :
          response.status === 503 ? 'Full search is unavailable.' : 'Unable to understand the message.')
        return
      }
      const draft = await response.json()
      history.replaceState(null, '', '/replies/' + draft.id)
      setResult(draft)
    } catch {
      setError('Could not reach Vesper. Your message is still here.')
    } finally {
      setBusy(false)
    }
  }

  if (opening) return <p role="status">Opening reply…</p>
  function reset() {
    history.replaceState(null, '', '/')
    setResult(null)
  }
  if (result) {
    return (
      <div className="results enter">
        <div className="customer-turn">
          <div className="section-heading">
            <h3>Customer message</h3>
            {result.failure || result.final_text ? (
              <Button variant="ghost" size="sm" onClick={() => { setMessage(''); reset() }}>
                New message
              </Button>
            ) : (
              <Button variant="ghost" size="sm" onClick={reset}>
                <PencilLine /> Edit message
              </Button>
            )}
          </div>
          <p>{message}</p>
        </div>
        <Result {...result} onSaved={saved => setResult(current =>
          current?.id === result.id ? { ...current, ...saved } : current
        )} />
      </div>
    )
  }

  return (
    <div className="welcome enter">
      {children}
      <form className="composer" onSubmit={draft}>
        <Textarea
          id="customer-input"
          aria-label="Customer message"
          placeholder="Paste the customer’s message here…"
          autoComplete="off"
          maxLength={32000}
          value={message}
          readOnly={busy}
          onChange={event => setMessage(event.target.value)}
        />
        <div className="composer-actions">
          {error && <p role="alert">{error}</p>}
          <Button type="submit" disabled={!message.trim() || busy}>
            {busy ? <>Drafting <LoaderCircle className="animate-spin" /></> : <>Draft <ArrowUp /></>}
          </Button>
        </div>
      </form>
    </div>
  )
}
