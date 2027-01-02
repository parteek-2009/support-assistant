import { useLayoutEffect, useRef, useState, type ReactNode } from 'react'
import { ArrowUp, Check, FileText, LockKeyhole, Pencil, ThumbsDown, ThumbsUp } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import type { DraftResult } from './Result'
import type { Saved } from './SavedReply'
import './review.css'

export type Feedback = {
  rating: 'up' | 'down' | null
  version: string | null
  reason: string | null
  comments: string[]
}

type ReviewProps = {
  id: string
  notes?: ReactNode
  initial?: Feedback
} & ({
  onSaved: (saved: Saved) => void
  reply: DraftResult['reply']
  children: (compact: boolean) => ReactNode
} | { reply?: never; onSaved?: never; children?: never })

// Navigation remounts the workspace. Only unsent fields live in this tab.
type Save = { action: 'rating' | 'comment' | 'done'; body: string; rating?: Feedback['rating'] }
export const reviews = new Map<string, {
  text: string; editing: boolean; comment: string; enteredAfterRating: boolean; version: string | null
  retry?: Save
}>()

export function Review({ id, reply, notes, initial, children, onSaved }: ReviewProps) {
  const original = reply?.sentences.map(s => s.text).join(' ') ?? ''
  const pending = reviews.get(id)
  const [text, setText] = useState(pending?.text ?? original)
  const [editing, setEditing] = useState(pending?.editing ?? false)
  const edited = original !== text
  const [review, setReview] = useState<Feedback>(initial ?? {
    rating: null, version: null, reason: null, comments: [],
  })
  const [comment, setComment] = useState(pending?.comment ?? '')
  const [enteredAfterRating, setEnteredAfterRating] = useState(
    !!pending?.enteredAfterRating && pending.version === review.version)
  const [retry, setRetry] = useState<Save | undefined>(pending?.retry)
  useLayoutEffect(() => {
    if (edited || comment || retry) reviews.set(id, {
      text, editing, comment, enteredAfterRating, version: review.version, retry,
    })
    else reviews.delete(id)
  }, [id, edited, text, editing, comment, enteredAfterRating, review.version, retry])
  const [busy, setBusy] = useState(false)
  const locked = busy || !!retry
  const [ack, setAck] = useState(false)
  const input = useRef<HTMLTextAreaElement>(null)
  const feedbackId = 'feedback-' + id
  const needsReason = review.rating === 'down' && !review.reason
  const fresh = !!comment.trim() && (!needsReason || enteredAfterRating)
  const blocked = !text.trim() ? 'Enter a reply to continue.' : !review.rating
    ? 'Rate this draft to continue.' : needsReason && !fresh ? 'Add a new reason in private chat.' : ''

  function submit(action: Save['action'], rating?: Feedback['rating']) {
    if (locked || (action === 'rating' && rating === review.rating)) return
    if ((action === 'comment' && !fresh) || (action === 'done' && blocked)) return
    const payload = action === 'rating' ? { rating }
      : action === 'comment' ? { text: comment, version: review.version, request_id: crypto.randomUUID() }
      : { text, comment, version: review.version }
    void send({ action, rating, body: JSON.stringify(payload) })
  }

  async function send(operation: Save) {
    const { action, rating, body } = operation
    setBusy(true)
    setRetry(operation)
    setAck(false)
    try {
      const path = '/api/messages/' + id
      if (retry && action === 'done') {
        // Done may already have committed. Never send a second score or replace a saved reply.
        const response = await fetch(path)
        if (!response.ok || response.redirected) throw new Error()
        const saved = await response.json()
        if (saved.done_at) {
          if (saved.final_text !== text || saved.review.version !== review.version) throw new Error()
          reviews.delete(id)
          return onSaved?.(saved)
        }
      }
      const response = await fetch(path + '/' + action, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body,
      })
      if (response.redirected) return window.location.replace('/login')
      if (!response.ok) throw new Error()
      const data = await response.json()
      setRetry(undefined)
      if (action === 'done') {
        reviews.delete(id)
        return onSaved?.(data)
      }
      setReview(data)
      if (action === 'comment') {
        setComment('')
        setAck(true)
      } else if (rating === 'down') {
        setEnteredAfterRating(false)
        requestAnimationFrame(() => input.current?.focus())
      }
    } catch {
      setRetry(operation)
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      {reply && (
        <section className="question">
          <div className="draft-head">
            <h3><FileText size={17} /> {reply.confidence ? 'Draft reply' : 'Clarification'}</h3>
            {reply.confidence && <span className={'confidence ' + reply.confidence}>{reply.confidence}</span>}
          </div>
          {editing ? (
            <Textarea autoFocus aria-label="Edit reply" className="reply-editor"
              value={text} disabled={locked} onChange={event => setText(event.target.value)} />
          ) : edited && <p>{text}</p>}
          {children(editing || edited)}
          {edited && <small className="edit-hint">Edited · Check the original sources against your changes.</small>}
          <div className="draft-footer">
            <div role="group" aria-label="Rate this draft" className="rating">
              {(['up', 'down'] as const).map(value => (
                <Button key={value} size="icon-sm" variant="ghost" aria-label={'Thumbs ' + value}
                  aria-pressed={(retry?.rating ?? review.rating) === value} disabled={locked}
                  onClick={() => submit('rating', value)}>
                  {value === 'up' ? <ThumbsUp /> : <ThumbsDown />}
                </Button>
              ))}
            </div>
            <Button variant="ghost" size="sm" disabled={locked} onClick={() => setEditing(!editing)}>
              <Pencil /> {editing ? 'Preview' : 'Edit'}
            </Button>
            <Button size="sm" disabled={locked || !!blocked} aria-describedby="review-hint"
              onClick={() => submit('done')}><Check />Done</Button>
          </div>
          <small id="review-hint" role="status">{blocked}</small>
        </section>
      )}
      <section className="private-note">
        <h3><LockKeyhole size={15} /> Private chat</h3>
        {notes}
        {review.comments.map((item, i) => <p key={i} className="comment">{item}</p>)}
        {review.reason && <p className="comment"><b>Rating reason</b><span>{review.reason}</span></p>}
        {needsReason && <label htmlFor={feedbackId}>What needs changing?</label>}
        <div className="private-input">
          <Textarea id={feedbackId} ref={input} aria-label="Private feedback" value={comment}
            placeholder={needsReason ? 'Give a reason for your rating…' : 'Leave private feedback…'}
            disabled={locked} onChange={e => {
              if (needsReason && e.target.value.trim() !== comment.trim()) setEnteredAfterRating(true)
              setComment(e.target.value)
              setAck(false)
            }}
            onKeyDown={e => {
              if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault()
                submit('comment')
              }
            }} />
          <Button size="icon-sm" aria-label="Add private message" disabled={locked || !fresh}
            onClick={() => submit('comment')}><ArrowUp /></Button>
        </div>
        {ack && <p role="status">Feedback saved for this message.</p>}
        {retry && !busy && <div className="interruption">
          <p role="alert">Could not save your review. Keep this tab open and try again. Refreshing or closing it may lose your changes.</p>
          <Button onClick={() => send(retry)}>Retry save</Button>
        </div>}
      </section>
    </>
  )
}
