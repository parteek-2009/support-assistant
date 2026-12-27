import { useRef, useState } from 'react'
import {
  AlertTriangle,
  ArrowUp,
  Check,
  ChevronDown,
  CircleAlert,
  CircleCheck,
  FileText,
  LoaderCircle,
  LockKeyhole,
  Pencil,
  RefreshCw,
  ThumbsDown,
  ThumbsUp,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { Input } from '@/components/ui/input'
import { attempts, billingRef, feedbackPrompt, missingInfo, time, type SourcePreview, type Turn } from './demo'
import { Citation, Copy, Progress, Reply, Tip } from './controls'

type ReviewProps = {
  t: Turn
  patch: (values: Partial<Turn>) => void
  inspect: (card: SourcePreview) => void
  save: () => void
  retry: () => void
  reopen: () => void
  setShort: (on: boolean) => void
}

export function Customer({ t }: { t: Turn }) {
  return (
    <div className="customer-message">
      <div className="item-label">
        Customer <time>{time(t.created)}</time>
      </div>
      <div>{t.question}</div>
    </div>
  )
}

function Meta({ t }: { t: Turn }) {
  return (
    <div className="meta">
      {t.labels.length ? (
        t.labels.map((label) => (
          <span className="label-tag" key={label}>
            {label}
          </span>
        ))
      ) : (
        <span className="label-tag">Clarify</span>
      )}
      <span className={'confidence ' + t.confidence.toLowerCase().split(' ')[0]}>
        <i />
        {t.confidence}
        {t.confidence === 'Not sure' ? '' : ' confidence'}
      </span>
    </div>
  )
}

function privateReply(msg: string, t: Turn, setShort: (on: boolean) => void) {
  if (/shorter|brief|concise/i.test(msg)) {
    setShort(true)
    return 'I’ll keep future sample replies shorter for this session.'
  }
  if (/longer|normal length|more detail/i.test(msg)) {
    setShort(false)
    return 'I’ll use the full sample replies again.'
  }
  if (/why|source|explain|confidence/i.test(msg)) return t.note
  return 'I’ve attached your comment to this draft. You can edit the customer reply above.'
}

export function Review({ t, patch, inspect, retry, reopen, save, setShort }: ReviewProps) {
  const feedbackBox = useRef<HTMLTextAreaElement>(null)
  const [editing, setEditing] = useState(false)
  const [details, setDetails] = useState(false)
  const [reasonError, setReasonError] = useState(false)
  const failed = t.scenario === 'failed'
  const hasReply = failed ? t.choice !== undefined : !!t.original
  const blocked = missingInfo(t)
  const saved = t.status === 'saved'
  const needsFeedback = t.rating === 'down' && !t.messages.some((m) => m.ratingReason)
  function rate(rating: Turn['rating']) {
    patch({ rating })
    if (rating === 'down') requestAnimationFrame(() => feedbackBox.current?.focus())
  }
  function feedback() {
    const text = t.feedback.trim()
    if (!text) {
      setReasonError(true)
      return
    }
    patch({
      messages: [
        ...t.messages,
        { author: 'Meera', text, ratingReason: needsFeedback },
        { author: 'Assistant', text: privateReply(text, t, setShort) },
      ],
      feedback: '',
    })
    setReasonError(false)
    requestAnimationFrame(() => feedbackBox.current?.scrollIntoView({ block: 'nearest' }))
  }
  function confirmBilling() {
    const line = 'You can pay for this annual subscription by bank transfer.'
    patch({
      original: line,
      reply: line,
      confidence: 'High',
      claims: [{ line, refs: [billingRef] }],
      note: 'You confirmed this payment method for this sample reply only. The knowledge base is unchanged.',
      seconds: [0.64, 0.83, 1.05, 0.37],
      costs: [0.000055, 0, 0.00677, 0],
      messages: [
        ...t.messages,
        {
          author: 'Meera',
          text: 'I confirm bank transfer is available for this annual subscription only.',
        },
      ],
    })
  }
  if (t.status === 'working') return <Progress turn={t} />
  if (t.status === 'error')
    return (
      <div className="interrupted">
        <Progress turn={t} />
        <div className="error-block" role="alert">
          <CircleAlert />
          <div>
            <h3>Search interrupted</h3>
            <p>The sample search timed out. Your message is still here.</p>
            <Button size="sm" onClick={retry}>
              <RefreshCw />
              Retry search
            </Button>
          </div>
        </div>
      </div>
    )
  if (saved)
    return (
      <article className="saved-reply">
        <div className="item-label">
          <CircleCheck size={14} />
          Final reply <time>{time(t.savedAt!)}</time>
        </div>
        <div className="bubble">{t.reply}</div>
        <div className="saved-actions">
          <Button variant="ghost" size="sm" onClick={() => setDetails(!details)} aria-expanded={details}>
            Review details
            <ChevronDown size={14} />
          </Button>
          <Button
            size="sm"
            variant="ghost"
            onClick={() => {
              reopen()
              setEditing(true)
            }}
          >
            <Pencil />
            Edit
          </Button>
          <Copy text={t.reply} />
        </div>
        {details && (
          <section className="saved-info">
            <Meta t={t} />
            <b>Original draft</b>
            {failed ? (
              <div>{attempts[t.choice!].reply}</div>
            ) : (
              <Reply turn={{ ...t, edited: false }} inspect={inspect} />
            )}
            <b>Private feedback · {t.rating === 'up' ? 'Thumbs up' : 'Thumbs down'}</b>
            {t.messages.map((m, i) => (
              <p key={i}>
                {m.ratingReason ? 'Rating reason' : m.author} · {m.text}
              </p>
            ))}
            {t.reason && <p>Override · {t.reason}</p>}
            <p>{t.note}</p>
          </section>
        )}
      </article>
    )

  return (
    <div className="review enter">
      {failed && (
        <section className="warning" role="alert">
          <AlertTriangle size={19} />
          <div>
            <h3>Checks failed</h3>
            <p>The retry also failed. Review both attempts privately before using either one.</p>
          </div>
        </section>
      )}
      {!hasReply && !failed && (
        <div className="handoff">
          <Meta t={t} />
          <h3>No customer draft</h3>
          <p>{t.note}</p>
        </div>
      )}
      {hasReply && (
        <section className={'draft-card' + (failed ? ' override' : '')}>
          <div className="draft-head">
            <h3>
              <FileText size={17} />
              {failed ? 'Private review · Attempt ' + (t.choice! + 1) : 'Draft reply'}
            </h3>
            <Meta t={t} />
          </div>
          {editing ? (
            <Textarea
              autoFocus
              className="reply-editor"
              aria-label="Edit reply"
              value={t.reply}
              disabled={t.saving}
              onChange={(e) => patch({ reply: e.target.value, edited: e.target.value !== t.original })}
            />
          ) : (
            <Reply turn={t} inspect={inspect} />
          )}
          {t.edited && (
            <small className="edit-hint">Edited · Check the original sources against your changes.</small>
          )}
          {failed && (
            <label className="reason">
              Reason for overriding the check
              <Input
                value={t.reason}
                disabled={t.saving}
                placeholder="Why is this reply safe to use?"
                onChange={(e) => patch({ reason: e.target.value })}
              />
            </label>
          )}
          <div className="draft-footer">
            <div className="rating" role="group" aria-label="Rate this draft">
              <Tip label="Thumbs up">
                <Button
                  size="icon-sm"
                  variant="ghost"
                  aria-label="Thumbs up"
                  aria-pressed={t.rating === 'up'}
                  disabled={t.saving}
                  onClick={() => rate('up')}
                >
                  <ThumbsUp />
                </Button>
              </Tip>
              <Tip label="Thumbs down">
                <Button
                  size="icon-sm"
                  variant="ghost"
                  aria-label="Thumbs down"
                  aria-pressed={t.rating === 'down'}
                  disabled={t.saving}
                  onClick={() => rate('down')}
                >
                  <ThumbsDown />
                </Button>
              </Tip>
            </div>
            <div className="review-actions">
              <Button variant="ghost" size="sm" disabled={t.saving} onClick={() => setEditing(!editing)}>
                <Pencil />
                {editing ? 'Preview' : 'Edit'}
              </Button>
              <Button
                size="sm"
                className="primary"
                aria-describedby={'hint-' + t.id}
                disabled={!!blocked || t.saving}
                onClick={save}
              >
                {t.saving ? <LoaderCircle className="animate-spin" /> : <Check />}
                {t.saving ? 'Saving…' : t.saveError ? 'Retry save' : 'Done'}
              </Button>
            </div>
          </div>
          {!!blocked && (
            <small id={'hint-' + t.id} className="save-hint" role="status">
              {blocked}
            </small>
          )}
          {t.saveError && (
            <p className="inline-error" role="alert">
              Couldn’t save the reply. Your edit and rating are still here.
            </p>
          )}
        </section>
      )}

      <section className="private">
        <div className="section-heading">
          <h3>
            <LockKeyhole size={15} />
            Private chat
          </h3>
        </div>
        {t.scenario === 'billing' && !hasReply ? (
          <div className="mb-4">
            <p className="private-note">
              Can you confirm that bank transfers are accepted for this customer’s annual subscription?{' '}
              <Citation reference={billingRef} turn={t} inspect={inspect} />
            </p>
            <Button size="sm" variant="outline" onClick={confirmBilling}>
              Confirm for this reply only
            </Button>
          </div>
        ) : (
          <p className="private-note">
            {hasReply || failed
              ? t.note
              : 'No reply has been sent. Paste another customer message below to continue this conversation.'}
          </p>
        )}
        {failed && (
          <div className="attempts">
            {attempts.map((a, i) => (
              <div key={i} className={t.choice === i ? 'chosen' : ''}>
                <div className="section-heading">
                  <b>Attempt {i + 1}</b>
                  <small>Checks failed · Not sure</small>
                </div>
                <p>
                  {a.reply}
                  {a.refs.map((ref) => (
                    <Citation key={ref.n} reference={ref} turn={t} inspect={inspect} />
                  ))}
                </p>
                <p className="inline-error">{a.reason}</p>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={t.saving || t.choice === i}
                  onClick={() => {
                    patch({
                      choice: i,
                      original: a.reply,
                      reply: a.reply,
                      edited: false,
                      rating: null,
                      reason: '',
                      feedback: '',
                      messages: [],
                    })
                    setEditing(false)
                    requestAnimationFrame(() =>
                      document.querySelector('.override')?.scrollIntoView({ block: 'nearest' }),
                    )
                  }}
                >
                  {t.choice === i ? 'Selected' : 'Review attempt ' + (i + 1)}
                </Button>
              </div>
            ))}
          </div>
        )}
        {t.messages.map((m, index) => (
          <p className={'note-message ' + m.author} key={index}>
            <b>{m.ratingReason ? 'Rating reason' : m.author}</b>
            {m.text}
          </p>
        ))}
        {needsFeedback && (
          <label className="feedback-prompt" htmlFor={'comment-' + t.id}>
            {feedbackPrompt} <small>Required</small>
          </label>
        )}
        <div className="private-input">
          <Textarea
            id={'comment-' + t.id}
            ref={feedbackBox}
            aria-label="Private feedback"
            disabled={t.saving}
            placeholder={
              needsFeedback ? 'Give a reason for your rating…' : 'Ask about this reply or leave feedback…'
            }
            onChange={(e) => {
              setReasonError(false)
              patch({ feedback: e.target.value })
            }}
            value={t.feedback}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault()
                feedback()
              }
            }}
          />
          <Tip label="Add private message">
            <Button
              className="primary"
              size="icon-sm"
              aria-label="Add private message"
              disabled={t.saving}
              onClick={feedback}
            >
              <ArrowUp />
            </Button>
          </Tip>
        </div>
        {reasonError && (
          <p role="alert" className="inline-error">
            Write a private message first.
          </p>
        )}
      </section>
    </div>
  )
}

export function PastTurn({ t }: { t: Turn }) {
  return (
    <div className="past">
      <Customer t={t} />
      {t.savedAt ? (
        <article className="saved-reply">
          <div className="item-label">
            Final reply<time>{time(t.savedAt)}</time>
          </div>
          <div className="bubble">{t.reply}</div>
          <Copy text={t.reply} />
        </article>
      ) : (
        <p className="history-note">
          <LockKeyhole size={13} />
          {t.labels.join(' · ')} · {t.note}
        </p>
      )}
    </div>
  )
}
