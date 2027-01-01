import { useState } from 'react'
import { Dialog } from 'radix-ui'
import { BookOpen, FileCheck2, LockKeyhole, X } from 'lucide-react'
import { Review, type Feedback } from './Review'
import { SavedReply, type Saved } from './SavedReply'
import { Source, Sources } from './Sources'
import { Button } from '@/components/ui/button'

type Card = { id: string; text: string }
type Issue =
  | { label: 'unclear'; question: string; private_reason: string }
  | { label: 'account' | 'ops' | 'bug'; confidence?: 'Not sure'; private_reason: string }
  | { label: 'kb'; cards: Card[]; private_reason?: string; confidence?: 'Not sure' }

type Citation = { id: string; quote: string }
export type DraftResult = {
  id: string
  review?: Feedback
  final_text?: string | null
  done_at?: string
  timing: { stages: Record<string, number>; duration_ms: number; cost_usd: number }
  facts?: Record<string, string>
  issues: Issue[]
  reply?: {
    sentences: { text: string; citations: Citation[] }[]
    confidence?: 'High' | 'Medium' | 'Low'
  }
  correction?: string
  failure?: { text: string; confidence: 'Not sure'; reason: string }
}

function Reply({ reply, cards, facts, compact }: { compact: boolean; reply: NonNullable<DraftResult['reply']>; cards: Card[]; facts?: DraftResult['facts'] }) {
  const refs = reply.sentences.flatMap(s => s.citations)
  const [evidence, setEvidence] = useState<Citation | null>(() => {
    const index = new URLSearchParams(location.search).get('cite')
    return index === null ? null : refs[Number(index)] ?? null
  })
  function open(ref: Citation | null) {
    history.replaceState(null, '', location.pathname + (ref ? '?cite=' + refs.indexOf(ref) : ''))
    setEvidence(ref)
  }
  return (
    <>
      <p>{compact && refs.length > 0 && <strong>Original sources</strong>}{reply.sentences.map(({ text, citations }, i) => (
        <span key={i}>
          {!compact && text}
          {citations.map((ref, j) => {
            const rank = cards.findIndex(card => card.id === ref.id)
            return (
              <button
                key={j}
                className="cite"
                aria-label={`Show evidence for ${ref.id}`}
                aria-expanded={evidence === ref}
                onClick={() => open(ref)}
              >
                {rank < 0 ? <FileCheck2 size={14} /> : rank + 1}
              </button>
            )
          })}{' '}
        </span>
      ))}</p>
      {evidence && (
        <Source title={facts?.[evidence.id] ? 'Confirmed fact · ' + evidence.id : evidence.id}
          body={facts?.[evidence.id] ?? cards.find(card => card.id === evidence.id)?.text ?? evidence.quote}
          quote={evidence.quote} close={() => open(null)} />
      )}
    </>
  )
}

export function Result({ id, review, issues, reply, correction, failure, facts, timing, final_text, done_at, onSaved }:
  DraftResult & { onSaved: (saved: Saved) => void }) {
  const [show, setShow] = useState(false)
  const cards = issues.flatMap(issue => issue.label === 'kb' ? issue.cards : [])
  const sources = cards.length > 0 && <Sources issues={issues} reply={reply} timing={timing} />
  const mixed = issues.length > 1
  const notes = <>
    {correction && <p>{correction}</p>}
    {issues.map((issue, i) => issue.private_reason && (
      <p key={i}>
        {mixed && <strong>{issue.label} · </strong>}
        {'confidence' in issue && issue.confidence && <strong>Not sure · </strong>}
        {issue.private_reason}
      </p>
    ))}
  </>
  return (
    <>
      <div className="issue-list" aria-live="polite">
        <div className="result-tools">
          <div className="issue-labels">
            {issues.map((issue, i) => issue.label !== 'unclear' && (
              <span key={i}>{mixed && `${i + 1} · `}{issue.label}</span>
            ))}
          </div>
          {sources && (
            <Dialog.Root open={show} onOpenChange={setShow}>
              <Dialog.Trigger asChild>
                <Button variant="outline" size="sm" className="show-sources"><BookOpen /> Sources</Button>
              </Dialog.Trigger>
              <Dialog.Portal>
                <Dialog.Overlay className="evidence-shade" />
                <Dialog.Content className="evidence-dialog sources-dialog" aria-describedby={undefined}>
                  <div className="draft-head">
                    <Dialog.Title>Sources and timing</Dialog.Title>
                    <Dialog.Close asChild><Button size="icon-sm" variant="ghost" aria-label="Close sources"><X /></Button></Dialog.Close>
                  </div>
                  {sources}
                </Dialog.Content>
              </Dialog.Portal>
            </Dialog.Root>
          )}
        </div>
        {reply && final_text && done_at && review && (
          <SavedReply final_text={final_text} done_at={done_at} review={review} confidence={reply.confidence}>
            <Reply reply={reply} cards={cards} facts={facts} compact={false} />
            {notes}
          </SavedReply>
        )}
        {reply && !failure && !final_text && (
          <Review id={id} reply={reply} initial={review} notes={notes} onSaved={onSaved}>
            {compact => <Reply reply={reply} cards={cards} facts={facts} compact={compact} />}
          </Review>
        )}
        {(!reply || failure) && <section className="private-note">
          <h3><LockKeyhole size={15} /> Private note</h3>
          {failure && (
            <div className="failed-draft" role="alert">
              <div className="draft-head">
                <strong>Checks failed</strong>
                <strong>{failure.confidence}</strong>
              </div>
              <p>{failure.reason}</p>
              <h4>Final attempt · Read only</h4>
              <p>{failure.text}</p>
            </div>
          )}
          {notes}
        </section>}
      </div>
      {!show && sources}
    </>
  )
}
