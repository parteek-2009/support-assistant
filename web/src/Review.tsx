import { useRef, useState, type ReactNode } from 'react'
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
  notes: ReactNode
  initial?: Feedback
  onSaved: (saved: Saved) => void
  reply: DraftResult['reply']
  children: (compact: boolean) => ReactNode
}

export function Review({ id, reply, notes, initial, children, onSaved }: ReviewProps) {
  const original = reply?.sentences.map(s => s.text).join(' ') ?? ''
  const [text, setText] = useState(original)
  const [editing, setEditing] = useState(false)
  const edited = original !== text
  const [review, setReview] = useState<Feedback>(initial ?? {
    rating: null, version: null, reason: null, comments: [],
  })
  const [comment, setComment] = useState('')
  const [enteredAfterRating, setEnteredAfterRating] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [ack, setAck] = useState(false)
  const input = useRef<HTMLTextAreaElement>(null)
  const needsReason = review.rating === 'down' && !review.reason
  const fresh = !!comment.trim() && (!needsReason || enteredAfterRating)
  const blocked = !text.trim() ? 'Enter a reply to continue.' : !review.rating
    ? 'Rate this draft to continue.' : needsReason && !fresh ? 'Add a new reason in private chat.' : ''

  async function submit(action: 'rating' | 'comment' | 'done', rating?: Feedback['rating']) {
    if (busy || (action === 'rating' && rating === review.rating)) return
    if ((action === 'comment' && !fresh) || (action === 'done' && blocked)) return
    setBusy(true)
    setError('')
    setAck(false)
    try {
      const payload = action === 'rating' ? { rating }
        : action === 'comment' ? { text: comment, version: review.version }
        : { text, comment, version: review.version }
      const response = await fetch(`/api/messages/${id}/${action}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      if (response.redirected) return window.location.replace('/login')
      if (!response.ok) throw new Error()
      const data = await response.json()
      if (action === 'done') return onSaved(data)
      setReview(data)
      if (action === 'comment') {
        setComment('')
        setAck(true)
      } else if (rating === 'down') {
        setEnteredAfterRating(false)
        requestAnimationFrame(() => input.current?.focus())
      }
    } catch {
      setError('Could not save your review. Your changes are still here.')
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
              value={text} disabled={busy} onChange={event => setText(event.target.value)} />
          ) : edited && <p>{text}</p>}
          {children(editing || edited)}
          {edited && <small className="edit-hint">Edited · Check the original sources against your changes.</small>}
          <div className="draft-footer">
            <div role="group" aria-label="Rate this draft" className="rating">
              {(['up', 'down'] as const).map(value => (
                <Button key={value} size="icon-sm" variant="ghost" aria-label={'Thumbs ' + value}
                  aria-pressed={review.rating === value} disabled={busy}
                  onClick={() => submit('rating', value)}>
                  {value === 'up' ? <ThumbsUp /> : <ThumbsDown />}
                </Button>
              ))}
            </div>
            <Button variant="ghost" size="sm" disabled={busy} onClick={() => setEditing(!editing)}>
              <Pencil /> {editing ? 'Preview' : 'Edit'}
            </Button>
            <Button size="sm" disabled={busy || !!blocked} aria-describedby="review-hint"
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
        {needsReason && <label htmlFor="feedback">What needs changing?</label>}
        <div className="private-input">
          <Textarea id="feedback" ref={input} aria-label="Private feedback" value={comment}
            placeholder={needsReason ? 'Give a reason for your rating…' : 'Leave private feedback…'}
            disabled={busy} onChange={e => {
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
          <Button size="icon-sm" aria-label="Add private message" disabled={busy || !fresh}
            onClick={() => submit('comment')}><ArrowUp /></Button>
        </div>
        {ack && <p role="status">Feedback saved for this message.</p>}
        {error && <p role="alert">{error}</p>}
      </section>
    </>
  )
}
