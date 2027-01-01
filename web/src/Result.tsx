import { useState } from 'react'
import { BookOpen, ChevronDown, FileCheck2, LockKeyhole } from 'lucide-react'
import { Button } from '@/components/ui/button'

type Card = { id: string; text: string }
type Issue =
  | { label: 'unclear'; question: string; private_reason: string }
  | { label: 'account' | 'ops' | 'bug'; confidence?: 'Not sure'; private_reason: string }
  | { label: 'kb'; cards: Card[]; private_reason?: string; confidence?: 'Not sure' }

type Citation = { id: string; quote: string }
export type DraftResult = {
  issues: Issue[]
  reply?: {
    sentences: { text: string; citations: Citation[] }[]
    confidence?: 'High' | 'Medium' | 'Low'
  }
  correction?: string
  failure?: { text: string; confidence: 'Not sure'; reason: string }
}

function Reply({ reply, cards }: { reply: NonNullable<DraftResult['reply']>; cards: Card[] }) {
  const [evidence, setEvidence] = useState<Citation | null>(null)
  return (
    <section className="question">
      <div className="draft-head">
        <h3>{reply.confidence ? 'Customer draft' : 'Clarification'}</h3>
        {reply.confidence && <span className={`confidence ${reply.confidence}`}>{reply.confidence}</span>}
      </div>
      <p>{reply.sentences.map(({ text, citations }, i) => (
        <span key={i}>
          {text}
          {citations.map((ref, j) => {
            const rank = cards.findIndex(card => card.id === ref.id)
            return (
              <button
                key={j}
                className="cite"
                aria-label={`Show evidence for ${ref.id}`}
                aria-expanded={evidence === ref}
                onClick={() => setEvidence(evidence === ref ? null : ref)}
              >
                {rank < 0 ? <FileCheck2 size={14} /> : rank + 1}
              </button>
            )
          })}{' '}
        </span>
      ))}</p>
      {evidence && (
        <blockquote className="excerpt">
          <strong>{evidence.id}</strong>
          <p>{evidence.quote}</p>
        </blockquote>
      )}
    </section>
  )
}

function Cards({ cards, offset }: { cards: Card[]; offset: number }) {
  return cards.map(({ id, text }, rank) => {
    const [title, ...lines] = text.split('\n')
    return (
      <details key={id}>
        <summary>
          <span>{offset + rank + 1}</span>
          <strong>{title}</strong>
          <ChevronDown size={15} />
        </summary>
        {lines.length > 0 && <p>{lines.join('\n').trim()}</p>}
      </details>
    )
  })
}

export function Result({ issues, reply, correction, failure }: DraftResult) {
  const [show, setShow] = useState(false)
  const cards = issues.flatMap(issue => issue.label === 'kb' ? issue.cards : [])
  const hasCards = cards.length > 0
  const mixed = issues.length > 1
  return (
    <>
      <div className="issue-list" aria-live="polite">
        <div className="issue-labels">
          {issues.map((issue, i) => issue.label !== 'unclear' && (
            <span key={i}>{mixed && `${i + 1} · `}{issue.label}</span>
          ))}
        </div>
        {reply && !failure && <Reply reply={reply} cards={cards} />}
        <section className="private-note">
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
          {correction && <p>{correction}</p>}
          {issues.map((issue, i) => issue.private_reason && (
            <p key={i}>
              {mixed && <strong>{issue.label} · </strong>}
              {'confidence' in issue && issue.confidence && <strong>Not sure · </strong>}
              {issue.private_reason}
            </p>
          ))}
        </section>
        {hasCards && (
          <Button
            className="show-sources"
            aria-expanded={show}
            aria-controls="cards"
            onClick={() => setShow(!show)}
          >
            <BookOpen /> Sources
          </Button>
        )}
      </div>
      {hasCards && (
        <aside className={'retrieved' + (show ? ' open' : '')} id="cards">
          <h3><BookOpen size={16} /> Retrieved cards</h3>
          {issues.map((issue, i) => issue.label === 'kb' && (
            <section key={i}>
              {mixed && <h4>Issue {i + 1}</h4>}
              <Cards cards={issue.cards} offset={cards.indexOf(issue.cards[0])} />
            </section>
          ))}
        </aside>
      )}
    </>
  )
}
