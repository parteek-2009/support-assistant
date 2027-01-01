import { useState } from 'react'
import { BookOpen, ChevronDown, LockKeyhole } from 'lucide-react'
import { Button } from '@/components/ui/button'

type Card = { id: string; text: string }
export type Issue =
  | { label: 'unclear'; question: string; private_reason: string }
  | { label: 'account' | 'ops' | 'bug'; confidence?: 'Not sure'; private_reason: string }
  | { label: 'kb'; cards: Card[] }

function Cards({ cards }: { cards: Card[] }) {
  return cards.map(({ id, text }, rank) => {
    const [title, ...lines] = text.split('\n')
    return (
      <details key={id}>
        <summary>
          <span>{rank + 1}</span>
          <strong>{title}</strong>
          <ChevronDown size={15} />
        </summary>
        {lines.length > 0 && <p>{lines.join('\n').trim()}</p>}
      </details>
    )
  })
}

export function Result({ issues }: { issues: Issue[] }) {
  const [show, setShow] = useState(false)
  const hasCards = issues.some(issue => issue.label === 'kb')
  const mixed = issues.length > 1
  return (
    <>
      <div className="issue-list" aria-live="polite">
        {issues.map((issue, i) => (
          <section className="issue" key={i}>
            {issue.label === 'unclear' ? (
              <div className="question">
                <h3>Clarification</h3>
                <p>{issue.question}</p>
              </div>
            ) : (
              <div className="issue-labels">
                <span>{issue.label}</span>
                {mixed && <strong>Issue {i + 1}</strong>}
                {issue.label === 'kb' ? (
                  <>{issue.cards.length} cards retrieved</>
                ) : (
                  issue.confidence && <span className="unsure">{issue.confidence}</span>
                )}
              </div>
            )}
            {issue.label !== 'kb' && (
              <div className="private-note">
                <h3><LockKeyhole size={15} /> Private note</h3>
                <p>{issue.private_reason}</p>
              </div>
            )}
          </section>
        ))}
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
              <Cards cards={issue.cards} />
            </section>
          ))}
        </aside>
      )}
    </>
  )
}
