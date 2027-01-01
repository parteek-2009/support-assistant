import { useRef, useState } from 'react'
import { Dialog } from 'radix-ui'
import { BookOpen, FileCheck2, LockKeyhole, X } from 'lucide-react'
import { Review, type Feedback } from './Review'
import { SavedReply, type Saved } from './SavedReply'
import { Source, Sources } from './Sources'
import { Button } from '@/components/ui/button'

export type Card = { id: string; text: string }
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

export function cardsFor(issues: Issue[]) {
  return issues.flatMap(issue => issue.label === 'kb' ? issue.cards ?? [] : [])
}

export function sourceFor(ref: Citation, cards: Card[], facts?: DraftResult['facts']) {
  return {
    title: facts?.[ref.id] ? 'Confirmed fact · ' + ref.id : ref.id,
    body: facts?.[ref.id] ?? cards.find(card => card.id === ref.id)?.text ?? ref.quote,
    quote: ref.quote,
  }
}

function Reply({ reply, cards, facts, compact, pastId }: {
  compact: boolean; reply: NonNullable<DraftResult['reply']>; cards: Card[]; facts?: DraftResult['facts']; pastId?: string
}) {
  const refs = reply.sentences.flatMap(s => s.citations)
  const returnPath = useRef(location.pathname)
  const [evidence, setEvidence] = useState<Citation | null>(null)
  function open(ref: Citation | null) {
    if (ref) returnPath.current = location.pathname
    const path = pastId && ref ? '/replies/' + pastId : returnPath.current
    history.replaceState(null, '', path + (ref ? '?cite=' + refs.indexOf(ref) : ''))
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
      {evidence && <Source {...sourceFor(evidence, cards, facts)} close={() => open(null)} />}
    </>
  )
}

export type PastTurn = Omit<DraftResult, 'timing'> & { message: string; created_at: string }

function Notes({ issues, failure, correction }: Pick<DraftResult, 'issues' | 'failure' | 'correction'>) {
  const mixed = issues.length > 1
  return <>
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
    {correction && <p>{correction}</p>}
    {issues.map((issue, i) => issue.private_reason && (
      <p key={i}>
        {mixed && <strong>{issue.label} · </strong>}
        {'confidence' in issue && issue.confidence && <strong>Not sure · </strong>}
        {issue.private_reason}
      </p>
    ))}
  </>
}

export function PastResult({ turn, latest }: { turn: PastTurn; latest: boolean }) {
  const { final_text, done_at, reply, review, issues, facts } = turn
  const notes = <Notes {...turn} />
  if (final_text && done_at) {
    if (!latest) {
      return <SavedReply final_text={final_text} done_at={done_at}>
        {turn.correction || issues.some(issue => issue.private_reason) ? notes : null}
      </SavedReply>
    }
    const cards = cardsFor(issues)
    return <SavedReply final_text={final_text} done_at={done_at}
      review={review} confidence={reply?.confidence}>
      {reply && <Reply pastId={turn.id} reply={reply} cards={cards} facts={facts} compact={false} />}
      {notes}
    </SavedReply>
  }
  return <section className="private-note">
    <h3><LockKeyhole size={15} /> Private note</h3>
    {notes}
  </section>
}

export function Result({ id, review, issues, reply, correction, failure, facts, timing, final_text, done_at, onSaved }:
  DraftResult & { onSaved: (saved: Saved) => void }) {
  const [show, setShow] = useState(false)
  const cards = cardsFor(issues)
  const sources = cards.length > 0 && <Sources cards={cards} issues={issues} reply={reply} timing={timing} />
  const mixed = issues.length > 1
  const notes = <Notes issues={issues} failure={failure} correction={correction} />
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
          <SavedReply final_text={final_text} done_at={done_at} review={review} confidence={reply.confidence}
            showDetails={location.pathname === '/replies/' + id && location.search.includes('cite=')}>
            <Reply reply={reply} cards={cards} facts={facts} compact={false} />
            {notes}
          </SavedReply>
        )}
        {(reply || failure) && !final_text && (
          <Review id={id} reply={failure ? undefined : reply} initial={review} notes={notes} onSaved={onSaved}>
            {compact => reply && <Reply reply={reply} cards={cards} facts={facts} compact={compact} />}
          </Review>
        )}
        {!reply && !failure && <section className="private-note">
          <h3><LockKeyhole size={15} /> Private note</h3>
          {notes}
        </section>}
      </div>
      {!show && sources}
    </>
  )
}
