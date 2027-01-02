import type { DraftResult } from './Result'
import { AlertCircle, Check, LoaderCircle, PenLine, ScanText, Search, ShieldCheck } from 'lucide-react'
import './progress.css'

const stages = ['Understand', 'Search', 'Write', 'Safety checks'] as const
type Stage = typeof stages[number] | 'Save'
type Failure = Exclude<Stage, 'Safety checks'> | 'Host'
export const retryLabels: Record<Failure, string> = {
  Understand: 'Retry',
  Search: 'Retry search',
  Write: 'Retry writing',
  Save: 'Retry save',
  Host: 'Retry',
}

export type Timing = DraftResult['timing'] & { wait_ms?: number; costs?: Record<string, number> }
export type Update = {
  stage?: Stage
  issues?: DraftResult['issues']
  timing?: Timing
  attempt?: number
  failed?: Failure
  detail?: string
}
const icons = [ScanText, Search, PenLine, ShieldCheck]
const dollars = (n?: number) => n == null ? '—' : '$' + Number(n).toFixed(6)
const seconds = (ms: number) => (ms / 1000).toFixed(ms < 100 ? 3 : 2) + 's'

export function Progress({ stage, attempt, timing, failed }: Update) {
  const current = stages.findIndex(label => label === stage)
  return <section className="progress-box" aria-live="polite">
    <h3>{stage === 'Save' ? 'Saving your draft' :
      attempt === 2 ? 'Correcting and rechecking' : 'Preparing your draft'}</h3>
    {stages.map((label, i) => {
      const ms = timing?.stages[label]
      const active = label === stage
      const status = active ? failed ? 'Failed' : 'Running' : ms != null ? 'Complete'
        : stage === 'Save' || i < current ? 'Skipped' : 'Waiting'
      return <div key={label} className={'step ' + status}>
        <span>{active ? failed ? <AlertCircle /> : <LoaderCircle className="animate-spin" />
          : ms != null ? <Check /> : i + 1}</span>
        <span>{label}</span><i /><small>{status === 'Complete' ? seconds(ms!) : status}</small>
      </div>
    })}
  </section>
}

export function Details({ timing, live }: { timing: Timing; live?: boolean }) {
  const elapsed = Object.values(timing.stages).reduce((n, v) => n + v, 0)
  return <section className="generation-summary metrics">
    <h3>Generation details</h3>
    {stages.map((stage, i) => {
      const Icon = icons[i]
      const ms = timing.stages[stage]
      return <div key={stage}>
        <span><Icon size={14} />{stage}</span>
        <span>{ms == null ? live ? '—' : 'Skipped' : seconds(ms)}</span>
        <span>{dollars(timing.costs?.[stage])}</span>
        <i><b style={{ width: ((ms ?? 0) / (elapsed || 1) * 100) + '%' }} /></i>
      </div>
    })}
    <div>
      <strong>{live ? 'So far' : timing.wait_ms == null ? 'Server time' : 'Total wait'}</strong>
      <time>{seconds(live ? elapsed : timing.wait_ms ?? timing.duration_ms)}</time>
      <strong>{dollars(timing.cost_usd)}</strong>
    </div>
  </section>
}

export async function readProgress<T>(response: Response, update: (event: Update) => void): Promise<T | null> {
  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''
  while (true) {
    const { value, done } = await reader.read()
    if (done) throw new Error('Interrupted')
    const lines = (buffer + value).split('\n')
    buffer = lines.pop()!
    for (const line of lines) {
      const event = JSON.parse(line)
      // Values crossing the stream boundary aren't checked by TypeScript.
      if ((event.stage !== undefined && event.stage !== 'Save' && !stages.includes(event.stage)) ||
          (event.failed !== undefined && (typeof event.failed !== 'string' || !Object.hasOwn(retryLabels, event.failed)))) {
        update({ failed: 'Host', detail: 'Vesper sent an unknown progress step. Retry to reconnect.' })
        await reader.cancel()
        return null
      }
      if (event.result) return event.result
      if (event.failed) {
        update(event)
        return null
      }
      if (event.detail) throw new Error(event.detail)
      update(event)
    }
  }
}
