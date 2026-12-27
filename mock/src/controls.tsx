import { useState, type ReactNode } from 'react'
import {
  Check,
  ArrowRight,
  FlaskConical,
  LoaderCircle,
  BookOpenText,
  MessageSquare,
  FileCheck2,
  ChevronRight,
  Clipboard,
  AlertCircle,
  ScanText,
  Search,
  PenLine,
  ShieldCheck,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { Tooltip, TooltipTrigger, TooltipContent } from '@/components/ui/tooltip'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '@/components/ui/dialog'
import {
  examples, stages, total, cited, evidence,
  type CitationRef, type Evidence, type SourcePreview, type Turn,
} from './demo'

export function Tip({ label, children }: { label: string; children: ReactNode }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>{children}</TooltipTrigger>
      <TooltipContent sideOffset={6}>{label}</TooltipContent>
    </Tooltip>
  )
}

export function Modal({
  title,
  description,
  children,
  close,
}: {
  title: string
  description: string
  children: ReactNode
  close: () => void
}) {
  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (!open) close()
      }}
    >
      <DialogContent className="modal">
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>{description}</DialogDescription>
        </DialogHeader>
        {children}
      </DialogContent>
    </Dialog>
  )
}

export function Examples({ pick, close }: { pick: (q: string) => void; close: () => void }) {
  return (
    <Modal
      title="Try an example"
      description="Choose a sample message, then click Draft. All conversations and responses are simulated."
      close={close}
    >
      <div className="examples">
        {examples.map(([name, q, kind]) => (
          <button key={name} onClick={() => pick(q)}>
            <span>
              <b>{name}</b>
              <small>{kind}</small>
            </span>
            <span>{q}</span>
          </button>
        ))}
      </div>
    </Modal>
  )
}

type ComposerProps = {
  value: string
  followup: boolean
  change: (text: string) => void
  submit: () => void
  showExamples: () => void
}
export function Composer({ value, followup, change, submit, showExamples }: ComposerProps) {
  const [error, setError] = useState(false)
  function draft() {
    if (!value.trim()) {
      setError(true)
      document.getElementById('customer-input')?.focus()
      return
    }
    setError(false)
    submit()
  }
  const placeholder = followup ? 'Paste the customer’s next message…' : 'Paste the customer’s message here…'
  return (
    <div className={'composer-wrap' + (followup ? ' followup' : '')}>
      <div className="composer">
        <Textarea
          id="customer-input"
          aria-label="Customer message"
          value={value}
          onChange={(e) => {
            change(e.target.value)
            setError(false)
          }}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
              e.preventDefault()
              draft()
            }
          }}
          aria-invalid={error && !value.trim()}
          placeholder={placeholder}
        />
        <div className="composer-actions">
          <Button size="sm" variant="ghost" onClick={showExamples} className="examples-link">
            <FlaskConical />
            Try an example
          </Button>
          <Tip label="Ctrl + Enter">
            <Button onClick={draft} className="primary">
              Draft
              <ArrowRight />
            </Button>
          </Tip>
        </div>
      </div>
      {error && !value.trim() && (
        <p className="inline-error" role="alert">
          Paste a customer message before drafting.
        </p>
      )}
    </div>
  )
}

export function Copy({ text }: { text: string }) {
  const [status, setStatus] = useState<'Copy' | 'Copied' | 'Failed'>('Copy')
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text)
      setStatus('Copied')
    } catch {
      setStatus('Failed')
    }
    setTimeout(() => setStatus('Copy'), 2400)
  }
  return (
    <Button className="primary" size="sm" onClick={copy} aria-live="polite">
      {status === 'Copy' ? <Clipboard /> : status === 'Copied' ? <Check /> : <AlertCircle />}
      {status === 'Failed' ? 'Select and copy manually' : status}
    </Button>
  )
}

const stageIcons = [ScanText, Search, PenLine, ShieldCheck]

export function Progress({ turn: t, compact = false }: { turn: Turn; compact?: boolean }) {
  const elapsed = total(t.seconds)
  return (
    <section className={compact ? 'metrics' : 'progress-box'} aria-label="Generation details">
      <div className="section-heading">
        <h3>{compact ? 'Generation details' : 'Preparing your draft'}</h3>
        {compact && <small className="simulated">Simulated</small>}
      </div>
      <ol aria-live="polite">
        {stages.map((s, i) => {
          const StageIcon = stageIcons[i]
          const done = t.stage > i
          const skipped = t.seconds[i] === 0
          const error = t.status === 'error' && t.stage === i
          const active = t.stage === i && t.status === 'working'
          return (
            <li
              key={s}
              className={error ? 'error' : active ? 'active' : done && !skipped ? 'completed' : ''}
            >
              {!compact && (
                <span className="stage-dot">
                  {error ? (
                    <AlertCircle size={16} />
                  ) : active ? (
                    <LoaderCircle size={16} className="animate-spin" />
                  ) : done && !skipped ? (
                    <Check size={13} />
                  ) : (
                    i + 1
                  )}
                </span>
              )}
              <span className="stage-label">
                {compact && <StageIcon aria-hidden size={14} />}
                {s}
              </span>
              {!compact && (
                <div className="track">
                  <i style={active ? { animationDuration: t.seconds[i] + 's' } : undefined} />
                </div>
              )}
              <span className="duration">
                {skipped && done
                  ? 'Skipped'
                  : error
                    ? 'Failed'
                    : done
                      ? t.seconds[i].toFixed(2) + 's'
                      : active
                        ? 'Running'
                        : 'Waiting'}
              </span>
              {compact && <span>{skipped ? '—' : '$' + t.costs[i].toFixed(6)}</span>}
              {compact && (
                <div className="duration-bar" aria-hidden="true">
                  <i style={{ width: (elapsed ? (t.seconds[i] / elapsed) * 100 : 0) + '%' }} />
                </div>
              )}
            </li>
          )
        })}
      </ol>
      {compact && (
        <div className="total">
          <span>Total</span>
          <b>{elapsed.toFixed(2)}s</b>
          <b>${total(t.costs).toFixed(6)}</b>
        </div>
      )}
    </section>
  )
}

export function EvidenceIcon({ source }: { source: Evidence }) {
  const Icon =
    source.kind === 'Conversation' ? MessageSquare : source.kind === 'Fact' ? FileCheck2 : BookOpenText
  return <Icon size={16} strokeWidth={1.7} />
}

export function Sources({ turn: t, inspect }: { turn: Turn; inspect: (card: Evidence) => void }) {
  const show = t.stage >= 2
  const working = t.status === 'working'
  const refs = cited(t)
  return (
    <div className="sources">
      <section className="retrieved-panel" aria-label="Retrieved cards">
        <div className="section-heading">
          <h3>Retrieved cards</h3>
          <span className="count">{show ? t.cards.length : '—'}</span>
        </div>
        {t.edited && <p className="edit-hint">Citation labels refer to the original draft.</p>}
        {!show ? (
          <div className="waiting">
            {t.status === 'error' ? 'Search interrupted.' : 'Waiting for search…'}
          </div>
        ) : !t.cards.length ? (
          <div className="waiting">
            {t.labels.includes('kb') ? 'No matching cards.' : 'No search needed for this message.'}
          </div>
        ) : (
          <ol className="card-list">
            {t.cards.map((card, i) => {
              const used = refs.some((ref) => ref.n === i + 1)
              return (
                <li key={card.title}>
                  <button
                    onClick={() => inspect(card)}
                    aria-label={`Card ${i + 1}, ${card.title}${!working ? (used ? ', Cited' : ', Not cited') : ''}`}
                  >
                    <span className={'source-n' + (!working && used ? ' used' : '')}>{i + 1}</span>
                    <span className="source-desc">
                      <b>{card.title}</b>
                      <small>
                        {card.kind}
                        {!working && (
                          <span className={used ? 'cited' : ''}> · {used ? 'Cited' : 'Not cited'}</span>
                        )}
                      </small>
                    </span>
                    <ChevronRight size={14} />
                  </button>
                </li>
              )
            })}
          </ol>
        )}
      </section>
      {!working && t.status !== 'error' && <Progress turn={t} compact />}
    </div>
  )
}

export function Reply({ turn: t, inspect }: { turn: Turn; inspect: (card: SourcePreview) => void }) {
  if (t.edited || t.scenario === 'failed') {
    const originalRefs = cited(t)
    return (
      <>
        <div className="reply-text">{t.reply}</div>
        {originalRefs.length > 0 && (
          <div className="original-evidence">
            Original sources
            {originalRefs.map((ref) => (
              <Citation key={ref.n + ref.quote} reference={ref} turn={t} inspect={inspect} />
            ))}
          </div>
        )}
      </>
    )
  }
  return (
    <div className="reply-text">
      {t.claims.map((c) => (
        <span key={c.line}>
          {c.line}
          {c.refs.map((ref) => (
            <Citation key={ref.n} reference={ref} turn={t} inspect={inspect} />
          ))}{' '}
        </span>
      ))}
    </div>
  )
}

export function Citation({
  reference: { n, quote },
  turn,
  inspect,
}: {
  reference: CitationRef
  turn: Turn
  inspect: (source: SourcePreview) => void
}) {
  const source = evidence(turn, n)
  return (
    <Tip label={source.title}>
      <button
        className="citation"
        aria-label={'Open source: ' + source.title}
        onClick={() => inspect({ ...source, quote })}
      >
        {n || <FileCheck2 size={13} />}
      </button>
    </Tip>
  )
}
