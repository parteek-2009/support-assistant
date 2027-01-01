import { Dialog } from 'radix-ui'
import { useState } from 'react'
import { ChevronRight } from 'lucide-react'
import type { DraftResult } from './Result'
import { Button } from '@/components/ui/button'
import './sources.css'

type SourceProps = { title: string; body: string; quote?: string; close: () => void }

export function Source({ title, body, quote, close }: SourceProps) {
  const start = quote ? body.indexOf(quote) : -1
  return (
    <Dialog.Root open onOpenChange={open => { if (!open) close() }}>
      <Dialog.Portal>
        <Dialog.Overlay className="evidence-shade" />
        <Dialog.Content className="evidence-dialog">
          <Dialog.Title>{title}</Dialog.Title>
          <Dialog.Description className="evidence-body">
            {quote && start >= 0 && body.lastIndexOf(quote) === start
              ? <>{body.slice(0, start)}<mark>{quote}</mark>{body.slice(start + quote.length)}</>
              : body}
          </Dialog.Description>
          <Dialog.Close asChild><Button>Close source</Button></Dialog.Close>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}

type SourcesProps = Pick<DraftResult, 'issues' | 'reply' | 'timing'>

export function Sources({ issues, reply, timing }: SourcesProps) {
  const cards = issues.flatMap(i => i.label === 'kb' ? i.cards : [])
  const cited = new Set(reply?.sentences.flatMap(s => s.citations.map(c => c.id)))
  const [selected, select] = useState<number | null>(null)
  const card = selected === null ? null : cards[selected]
  return (
    <aside className="retrieved">
      <section className="card-list">
        <h3>Retrieved cards <span>{cards.length}</span></h3>
        {issues.map((issue, i) => issue.label === 'kb' && (
          <section key={i}>
            {issues.length > 1 && <h4>Issue {i + 1}</h4>}
            {issue.cards.map(item => {
              const index = cards.indexOf(item)
              const used = cited.has(item.id)
              return (
                <button key={item.id} className={used ? 'used' : ''} onClick={() => select(index)}>
                  <span>{index + 1}</span>
                  <span>
                    <strong>{item.text.split('\n')[0]}</strong>
                    <small>{used ? 'Cited' : 'Not cited'}</small>
                  </span>
                  <ChevronRight size={15} />
                </button>
              )
            })}
          </section>
        ))}
      </section>
      <section className="generation-summary">
        <h3>Generation details</h3>
        {['Understand', 'Search', 'Write', 'Safety checks'].map(stage =>
          timing.stages[stage] !== undefined && (
            <div key={stage}>{stage}<span>{(timing.stages[stage] / 1000).toFixed(3)}s</span></div>
          ))}
        <div>Server total <strong>{(timing.duration_ms / 1000).toFixed(2)}s · ${timing.cost_usd.toFixed(6)}</strong></div>
      </section>
      {card && <Source title={'Retrieved card · ' + card.id} body={card.text} close={() => select(null)} />}
    </aside>
  )
}
