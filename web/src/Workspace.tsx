import { useState, type FormEvent, type ReactNode } from 'react'
import { ArrowUp, LoaderCircle, PencilLine } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { Result, type DraftResult } from './Result'

export function DraftWorkspace({ children }: { children: ReactNode }) {
  const [message, setMessage] = useState('')
  const [result, setResult] = useState<DraftResult | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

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
          response.status === 503 ? 'Full search is unavailable.' : 'Unable to understand the message.')
        return
      }
      setResult(await response.json())
    } catch {
      setError('Could not reach Vesper. Your message is still here.')
    } finally {
      setBusy(false)
    }
  }

  if (result) {
    return (
      <div className="results enter">
        <div className="customer-turn">
          <div className="section-heading">
            <h3>Customer message</h3>
            {result.failure ? (
              <Button variant="ghost" size="sm" onClick={() => { setMessage(''); setResult(null) }}>
                New message
              </Button>
            ) : (
              <Button variant="ghost" size="sm" onClick={() => setResult(null)}>
                <PencilLine /> Edit message
              </Button>
            )}
          </div>
          <p>{message}</p>
        </div>
        <Result {...result} />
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
