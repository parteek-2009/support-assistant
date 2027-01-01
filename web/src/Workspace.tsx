import { useEffect, useLayoutEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { ArrowUp, Check, CircleCheck, LoaderCircle, PencilLine } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { cardsFor, PastResult, Result, sourceFor, type DraftResult, type PastTurn } from './Result'
import { Source } from './Sources'
import type { Active } from './History'

type Turn = DraftResult & PastTurn & { conversation_id: string; title: string; solved: boolean }

async function readTurn(id: string): Promise<Turn & { previous: PastTurn[]; latest_id: string }> {
  const response = await fetch('/api/messages/' + encodeURIComponent(id))
  if (response.redirected || response.status === 401) window.location.replace('/login')
  if (!response.ok) throw new Error()
  return response.json()
}

function Customer({ turn, children }: { turn: PastTurn; children?: ReactNode }) {
  return (
    <div className="customer-turn">
      <div className="section-heading">
        <h3>Customer message</h3>
        <time dateTime={turn.created_at}>{new Date(turn.created_at).toLocaleTimeString([], {
          hour: 'numeric', minute: '2-digit',
        })}</time>
        {children}
      </div>
      <p>{turn.message}</p>
    </div>
  )
}

export function DraftWorkspace({ children, menu, onCurrent, refreshHistory }: {
  children: ReactNode; menu: ReactNode; onCurrent: (active: Active) => void; refreshHistory: () => void
}) {
  const [message, setMessage] = useState('')
  const [result, setResult] = useState<Turn | null>(null)
  const [previous, setPrevious] = useState<PastTurn[]>([])
  const [linkedSource, setLinkedSource] = useState<ReturnType<typeof sourceFor> | null>(null)
  const currentTurn = useRef<HTMLDivElement>(null)
  const [busy, setBusy] = useState(false)
  const [resolving, setResolving] = useState(false)
  const [statusError, setStatusError] = useState(false)
  const [error, setError] = useState('')
  const [opening, setOpening] = useState(location.pathname.startsWith('/replies/'))

  const messageId = result?.id
  const conversationId = result?.conversation_id
  const solved = result?.solved
  // Navigation remounts this workspace. Only a displayed turn may change the URL.
  useLayoutEffect(() => {
    if (messageId && !linkedSource && location.pathname !== '/replies/' + messageId) {
      history.replaceState(null, '', '/replies/' + messageId)
    }
    currentTurn.current?.scrollIntoView({ block: 'start' })
  }, [messageId, linkedSource])
  useEffect(() => {
    onCurrent(conversationId && messageId ? { id: conversationId, message_id: messageId } : null)
  }, [conversationId, messageId, onCurrent])

  async function changeStatus() {
    if (!result || busy || resolving) return
    setResolving(true)
    setStatusError(false)
    try {
      const response = await fetch('/api/conversations/' + result.conversation_id + '/solved', {
        method: 'PUT', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ solved: !result.solved }),
      })
      if (response.redirected || response.status === 401) return window.location.replace('/login')
      if (!response.ok) throw new Error()
      const data = await response.json()
      refreshHistory()
      setResult(turn => turn?.id === result.id ? { ...turn, solved: data.solved } : turn)
    } catch {
      setStatusError(true)
    } finally {
      setResolving(false)
    }
  }

  useEffect(() => {
    if (!opening) return
    const id = location.pathname.split('/')[2]
    const index = new URLSearchParams(location.search).get('cite')
    readTurn(id).then(async target => {
      // A citation points to a specific reply. The composer always continues the latest turn.
      const { previous, ...saved } = target.latest_id === target.id ? target : await readTurn(target.latest_id)
      const ref = index === null ? null : target.reply?.sentences.flatMap(s => s.citations)[Number(index)]
      if (ref) setLinkedSource(sourceFor(ref, cardsFor(target.issues), target.facts))
      setPrevious(previous)
      setResult(saved)
    }).catch(() => setError('Could not open this reply.')).finally(() => setOpening(false))
  }, [opening])

  async function draft(event: FormEvent) {
    event.preventDefault()
    if (!message.trim() || busy || resolving) return
    setBusy(true)
    setError('')
    try {
      const response = await fetch('/api/draft', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message, conversation_id: result?.conversation_id }),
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
      // A save can outlive this visit. Refresh the sidebar, but keep the turn local.
      refreshHistory()
      if (result) setPrevious(past => [...past, result])
      setMessage('')
      setResult(draft)
    } catch {
      setError('Could not reach Vesper. Your message is still here.')
    } finally {
      setBusy(false)
    }
  }

  const canContinue = result && (!!result.final_text || !result.reply)
  const header = (
    <header className="chat-top">
      {menu}
      <strong>{result?.title || 'Vesper'}</strong>
      {result && (canContinue || solved) && (
        <Button size="sm" variant="ghost" className="solve" disabled={busy || resolving}
          aria-pressed={solved} title={solved ? 'Mark as open' : 'Mark as solved'} onClick={changeStatus}>
          {solved ? <CircleCheck /> : <Check />}{solved ? 'Solved' : 'It is solved'}
        </Button>
      )}
    </header>
  )
  if (opening) return <>{header}<p role="status">Opening conversation…</p></>
  const composer = (
    <form className="composer" onSubmit={draft}>
      <Textarea
        id="customer-input"
        aria-label={result ? 'Follow-up message' : 'Customer message'}
        placeholder={result ? 'Paste the customer’s next message…' : 'Paste the customer’s message here…'}
        autoComplete="off"
        maxLength={32000}
        value={message}
        readOnly={busy}
        onChange={event => setMessage(event.target.value)}
      />
      <div className="composer-actions">
        {error && <p role="alert">{error}</p>}
        <Button type="submit" disabled={!message.trim() || busy || resolving}>
          {busy ? <>Drafting <LoaderCircle className="animate-spin" /></> : <>Draft <ArrowUp /></>}
        </Button>
      </div>
    </form>
  )
  if (!result) return <>{header}<div className="welcome enter">{children}{composer}</div></>

  const latest = !result.final_text && [...previous].reverse().find(turn => turn.done_at)
  return (
    <>
      {header}
      {linkedSource && <Source {...linkedSource} close={() => {
        history.replaceState(null, '', '/replies/' + result.id)
        setLinkedSource(null)
      }} />}
      {statusError && <p role="alert">Could not change the solved status. Please try again.</p>}
      <div className="results enter">
        <div className="timeline">
          {previous.map(turn => (
            <div className="past" key={turn.id}>
              <Customer turn={turn} />
              <PastResult turn={turn} latest={turn === latest} />
            </div>
          ))}
          <div ref={currentTurn}>
            <Customer turn={result}>
              {result.reply && !result.final_text && !previous.length && (
                <Button variant="ghost" size="sm" onClick={() => {
                  history.replaceState(null, '', '/')
                  setMessage(result.message)
                  setResult(null)
                }}><PencilLine /> Edit message</Button>
              )}
            </Customer>
          </div>
        </div>
        <Result key={result.id} {...result} onSaved={saved => setResult(current =>
          current?.id === result.id ? { ...current, ...saved } : current
        )} />
        {canContinue && composer}
      </div>
    </>
  )
}
