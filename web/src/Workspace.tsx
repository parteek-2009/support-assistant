import { useEffect, useLayoutEffect, useRef, useState, useSyncExternalStore, type FormEvent, type ReactNode } from 'react'
import { ArrowUp, Check, CircleCheck, LoaderCircle, PencilLine } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { cardsFor, PastResult, Result, sourceFor, type DraftResult, type PastTurn } from './Result'
import { LiveSources, Source } from './Sources'
import { Details, Progress, readProgress, retryLabels, type Update } from './Progress'
import type { Active } from './History'
import { Activity } from './Activity'
import { Review, reviews } from './Review'

const questions = new Map<string, string>()
type Pending = Update & { requestId: string; started: number }
const pending = new Map<string, Pending>()
const listeners = new Set<() => void>()
function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => { listeners.delete(listener) }
}
function publish(path: string, value?: Pending) {
  if (value) pending.set(path, value)
  else pending.delete(path)
  listeners.forEach(listener => listener())
}
window.addEventListener('beforeunload', event => {
  if (!questions.size && !reviews.size && !pending.size) return
  event.preventDefault()
  event.returnValue = true
})

type Turn = DraftResult & PastTurn & {
  conversation_id: string; title: string; solved: boolean; tracking_missing?: boolean
}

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
  const [message, setMessage] = useState(() => questions.get(location.pathname) ?? '')
  const [editingFrom, setEditingFrom] = useState<string>()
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
  const started = useRef<number | null>(null)
  // A first-message edit and an unrelated new question can both be shown at /.
  const draftKey = messageId ? '/replies/' + messageId : editingFrom ?? '/'
  const active = useSyncExternalStore(subscribe, () => pending.get(draftKey))
  const progress: Update = active ?? {}
  useLayoutEffect(() => {
    if (!messageId || started.current == null) return
    const start = started.current
    started.current = null
    requestAnimationFrame(() => requestAnimationFrame(() => {
      const milliseconds = Math.round(performance.now() - start)
      setResult(turn => turn?.id === messageId ?
        { ...turn, timing: { ...turn.timing, wait_ms: milliseconds } } : turn)
      void fetch('/api/messages/' + messageId + '/wait', {
        method: 'PUT', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ milliseconds }), keepalive: true,
      }).then(async response => {
        if (response.ok && (await response.json()).tracking_missing) {
          setResult(turn => turn?.id === messageId ? { ...turn, tracking_missing: true } : turn)
        }
      }).catch(() => {})
    }))
  }, [messageId])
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
      setMessage(questions.get('/replies/' + saved.id) ?? '')
      setResult(saved)
    }).catch(() => setError('Could not open this reply.')).finally(() => setOpening(false))
  }, [opening])

  async function draft(event?: FormEvent) {
    event?.preventDefault()
    if (!message.trim() || busy || resolving) return
    if (event && pending.has(draftKey)) return
    const run = active ?? { started: performance.now(), requestId: crypto.randomUUID() }
    function update(change: Update) {
      publish(draftKey, { ...run, ...pending.get(draftKey), ...change })
    }
    update({ failed: undefined, detail: undefined })
    setBusy(true)
    setError('')
    try {
      const response = await fetch('/api/draft', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message, conversation_id: result?.conversation_id, live: true,
          request_id: run.requestId, resume: !!active?.stage }),
      })
      if (response.redirected || response.status === 401) {
        window.location.replace('/login')
        return
      }
      if (!response.ok) {
        const error = await response.json().catch(() => null)
        if (error?.detail !== 'Message storage unavailable.' && response.status >= 500) throw new Error()
        publish(draftKey)
        if (response.status === 409) {
          setError('This draft could not be recovered. Your question is here. Check Recent before starting again.')
          return
        }
        setError(error?.detail === 'Unable to write the reply.' ? error.detail :
          error?.detail === 'Message storage unavailable.' ? 'Could not save this draft. Your message is still here.' :
          response.status === 503 ? 'Full search is unavailable.' : 'Unable to understand the message.')
        return
      }
      const draft = await readProgress<Turn>(response, update)
      if (!draft) return
      started.current = run.started
      publish(draftKey)
      // A save can outlive this visit. Refresh the sidebar, but keep the turn local.
      refreshHistory()
      if (result) setPrevious(past => [...past, result])
      if (questions.get(draftKey) === message) questions.delete(draftKey)
      setMessage('')
      setResult(draft)
    } catch {
      update({ failed: 'Host', detail: 'Could not reach Vesper. Your message is still here.' })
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
  if (!result && error && location.pathname.startsWith('/replies/')) {
    return <>{header}<div className="results interruption">
      <p role="alert">{error} Your follow-up stays in this tab.</p>
      <Button onClick={() => { setError(''); setOpening(true) }}>Retry</Button>
    </div></>
  }
  const composer = (
    <form className="composer" onSubmit={draft}>
      <Textarea
        id="customer-input"
        aria-label={result ? 'Follow-up message' : 'Customer message'}
        placeholder={result ? 'Paste the customer’s next message…' : 'Paste the customer’s message here…'}
        autoComplete="off"
        maxLength={32000}
        value={message}
        readOnly={!!active}
        onChange={event => {
          const value = event.target.value
          if (value) questions.set(draftKey, value)
          else questions.delete(draftKey)
          setMessage(value)
        }}
      />
      <div className="composer-actions">
        {error && <p role="alert">{error}</p>}
        <Button type="submit" disabled={!message.trim() || !!active || resolving}>
          {active ? <>Drafting <LoaderCircle className="animate-spin" /></> : <>Draft <ArrowUp /></>}
        </Button>
      </div>
    </form>
  )
  const working = busy || progress.failed
  const preparing = <>
    <div>
      <div className="customer-turn">
        <h3>Customer message</h3>
        <blockquote>{message}</blockquote>
      </div>
      <Progress {...progress} />
      {progress.failed && <div className="interruption">
        <p role="alert">{progress.detail} Keep this tab open. Refreshing or closing it may lose your changes.</p>
        <Button onClick={() => draft()}>{retryLabels[progress.failed]}</Button>
      </div>}
    </div>
    {progress.issues && <LiveSources cards={cardsFor(progress.issues)} issues={progress.issues}
      timing={progress.timing} />}
  </>
  if (!result && working) return <>{header}<div className="results">{preparing}</div></>
  if (!result) return <>{header}<div className="welcome enter">{children}{composer}<Activity /></div></>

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
              {turn.failure && reviews.has(turn.id) && <Review id={turn.id} initial={turn.review} />}
            </div>
          ))}
          <div ref={currentTurn} hidden={!!working}>
            <Customer turn={result}>
              {result.reply && !result.final_text && !previous.length && (
                <Button variant="ghost" size="sm" onClick={() => {
                  history.replaceState(null, '', '/')
                  const key = 'edit:' + result.id
                  setEditingFrom(key)
                  setMessage(questions.get(key) ?? result.message)
                  setResult(null)
                }}><PencilLine /> Edit message</Button>
              )}
            </Customer>
            {result.tracking_missing && <p className="interruption" role="status">Detailed tracking unavailable.</p>}
          </div>
        </div>
        {working ? preparing : <>
          <Result key={result.id} {...result} onSaved={saved => setResult(current =>
            current?.id === result.id ? { ...current, ...saved } : current
          )} />
          {!cardsFor(result.issues).length && <Details timing={result.timing} />}
          {canContinue && composer}
        </>}
      </div>
    </>
  )
}
