import { Dialog } from 'radix-ui'
import { Fragment, useState } from 'react'
import { BookOpen, ChevronRight, X } from 'lucide-react'
import type { Card, DraftResult } from './Result'
import { Button } from '@/components/ui/button'
import './sources.css'
import { Details } from './Progress'

type SourceProps = { title: string; body: string; quote?: string; close: () => void }

export function Source({ title, body, quote, close }: SourceProps) {
  return (
    <Dialog.Root open onOpenChange={open => { if (!open) close() }}>
      <Dialog.Portal>
        <Dialog.Overlay className="evidence-shade" />
        <Dialog.Content className="evidence-dialog">
          <Dialog.Title>{title}</Dialog.Title>
          <Dialog.Description className="evidence-body">
            {quote ? body.split(quote).map((part, i) => (
              <Fragment key={i}>{i > 0 && <mark>{quote}</mark>}{part}</Fragment>
            )) : body}
          </Dialog.Description>
          <Dialog.Close asChild><Button>Close source</Button></Dialog.Close>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}

type SourcesProps = Pick<DraftResult, 'issues' | 'reply'> & { cards: Card[]; timing?: DraftResult['timing'] }

export function LiveSources(props: SourcesProps) {
  const [show, setShow] = useState(false)
  const panel = <Sources {...props} live />
  return <>
    <Dialog.Root open={show} onOpenChange={setShow}>
      <Dialog.Trigger asChild>
        <Button variant="outline" size="sm" className="live-sources"><BookOpen /> Sources</Button>
      </Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="evidence-shade" />
        <Dialog.Content className="evidence-dialog sources-dialog" aria-describedby={undefined}>
          <div className="draft-head">
            <Dialog.Title>Sources and timing</Dialog.Title>
            <Dialog.Close asChild><Button size="icon-sm" variant="ghost" aria-label="Close sources"><X /></Button></Dialog.Close>
          </div>
          {panel}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
    {!show && panel}
  </>
}

export function Sources({ cards, issues, reply, timing, live }: SourcesProps & { live?: boolean }) {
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
                    {!live && <small>{used ? 'Cited' : 'Not cited'}</small>}
                  </span>
                  <ChevronRight size={15} />
                </button>
              )
            })}
          </section>
        ))}
      </section>
      {timing && <Details timing={timing} live={live} />}
      {card && <Source title={'Retrieved card · ' + card.id} body={card.text} close={() => select(null)} />}
    </aside>
  )
}
