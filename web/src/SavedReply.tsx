import { useState, type ReactNode } from 'react'
import { Check, ChevronDown, CircleCheck, Clipboard } from 'lucide-react'
import { Button } from '@/components/ui/button'
import type { Feedback } from './Review'

export type Saved = { final_text: string; done_at: string; review: Feedback; tracking_missing?: boolean }

export function SavedReply({ final_text, done_at, review, confidence, children, showDetails = false }:
  { final_text: string; done_at: string; review?: Feedback; confidence?: string; children?: ReactNode; showDetails?: boolean }) {
  const [details, setDetails] = useState(showDetails)
  const [status, setStatus] = useState('Copy')

  async function copy() {
    try {
      await navigator.clipboard.writeText(final_text)
      setStatus('Copied')
    } catch {
      setStatus('Select and copy manually')
    }
    window.setTimeout(() => setStatus('Copy'), 2400)
  }

  return (
    <article className="saved-reply">
      <h3><CircleCheck size={16} /> Final reply
        <time dateTime={done_at}>{new Date(done_at).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })}</time>
      </h3>
      <p className="question">{final_text}</p>
      <div className="saved-actions">
        {children && <Button variant="ghost" size="sm" aria-expanded={details} onClick={() => setDetails(!details)}>
          {review ? 'Review details' : 'Private explanation'} <ChevronDown />
        </Button>}
        <Button size="sm" aria-live="polite" onClick={copy}>
          {status === 'Copied' ? <Check /> : <Clipboard />}{status}
        </Button>
      </div>
      {details && !review && <section className="private-note">{children}</section>}
      {details && review && (
        <section className="private-note">
          <h3>Original draft
            {confidence && <span className={'confidence ' + confidence}>{confidence}</span>}
          </h3>
          {children}
          <h3>Private feedback · <span>Thumbs {review.rating}</span></h3>
          {review.reason && <p><b>Rating reason</b> · <span>{review.reason}</span></p>}
          {review.comments.map((text, i) => <p key={i}>{text}</p>)}
        </section>
      )}
    </article>
  )
}
