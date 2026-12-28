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
import {
  feedbackPrompt,
  missingInfo,
  time,
  withFeedback,
  type SourcePreview,
  type Turn,
} from './demo'
import { Copy, Progress, Reply, Tip } from './controls'

type ReviewProps = {
  t: Turn
  patch: (values: Partial<Turn>) => void
  inspect: (card: SourcePreview) => void
  save: () => void
  retry: () => void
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

function FailedDraft({ t }: { t: Turn }) {
  return (
    <div className="failed-draft">
      <div className="section-heading">
        <b>Final attempt · Read only</b>
        <Meta t={t} />
      </div>
      <p>{t.failedDraft}</p>
      <p className="inline-error">{t.note}</p>
    </div>
  )
}

export function Review({ t, patch, inspect, retry, save }: ReviewProps) {
  const feedbackBox = useRef<HTMLTextAreaElement>(null)
  const [editing, setEditing] = useState(false)
  const [details, setDetails] = useState(false)
  const [feedbackStatus, setFeedbackStatus] = useState<'empty' | 'saved' | null>(null)
  const hasReply = !!t.original
  const blocked = missingInfo(t)
  const saved = t.status === 'saved'
  const needsFeedback = t.rating === 'down' && !t.messages.some((m) => m.ratingReason)
  function rate(rating: Turn['rating']) {
    setFeedbackStatus(null)
    patch({ rating })
    if (rating === 'down') requestAnimationFrame(() => feedbackBox.current?.focus())
  }
  function feedback() {
    if (!t.feedback.trim()) {
      setFeedbackStatus('empty')
      return
    }
    patch({ messages: withFeedback(t), feedback: '' })
    setFeedbackStatus('saved')
    requestAnimationFrame(() => feedbackBox.current?.scrollIntoView({ block: 'nearest' }))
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
          <Copy text={t.reply} />
        </div>
        {details && (
          <section className="saved-info">
            <Meta t={t} />
            <b>Original draft</b>
            <Reply turn={{ ...t, edited: false }} inspect={inspect} />
            <b>Private feedback · {t.rating === 'up' ? 'Thumbs up' : 'Thumbs down'}</b>
            {t.messages.map((m, i) => (
              <p key={i}>
                {m.ratingReason ? 'Rating reason' : m.author} · {m.text}
              </p>
            ))}
            <p>{t.note}</p>
          </section>
        )}
      </article>
    )

  return (
    <div className="review enter">
      {t.failedDraft && (
        <section className="warning" role="alert">
          <AlertTriangle size={19} />
          <div>
            <h3>Checks failed</h3>
            <p>The retry failed. The final attempt is visible in private chat only.</p>
          </div>
        </section>
      )}
      {!hasReply && !t.failedDraft && (
        <div className="handoff">
          <Meta t={t} />
          <h3>No customer draft</h3>
          <p>{t.note}</p>
        </div>
      )}
      {hasReply && (
        <section className="draft-card">
          <div className="draft-head">
            <h3>
              <FileText size={17} />
              Draft reply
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
        {t.failedDraft ? (
          <FailedDraft t={t} />
        ) : (
          <p className="private-note">
            {hasReply
              ? t.note
              : 'No reply has been sent. Paste another customer message below to continue this conversation.'}
          </p>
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
            placeholder={needsFeedback ? 'Give a reason for your rating…' : 'Leave private feedback…'}
            onChange={(e) => {
              setFeedbackStatus(null)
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
        {feedbackStatus === 'saved' && (
          <p className="save-hint" role="status">Feedback saved for this message.</p>
        )}
        {feedbackStatus === 'empty' && (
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
      ) : t.failedDraft ? (
        <section className="private">
          <h3><LockKeyhole size={15} />Checks failed · Private</h3>
          <FailedDraft t={t} />
        </section>
      ) : (
        <p className="history-note">
          <LockKeyhole size={13} />
          {t.labels.join(' · ')} · {t.note}
        </p>
      )}
    </div>
  )
}
