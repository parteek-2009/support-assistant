import { useEffect, useState, type RefObject } from 'react'
import { CircleCheck, MessageSquare, Plus, Search, X } from 'lucide-react'
import { Button } from '@/components/ui/button'

type Summary = { id: string; message_id: string; title: string; solved: boolean }
export type Active = Pick<Summary, 'message_id' | 'solved'> | null

export function History({ current, navigate, input }: {
  current: Active
  navigate: (id?: string) => void
  input: RefObject<HTMLInputElement | null>
}) {
  const [query, setQuery] = useState('')
  const [rows, setRows] = useState<Summary[] | null>(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    const timer = window.setTimeout(async () => {
      try {
        const response = await fetch('/api/conversations/search', {
          method: 'POST', signal, headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ query }),
        })
        if (response.redirected || response.status === 401) return window.location.replace('/login')
        if (!response.ok) throw new Error()
        const data = await response.json()
        if (!signal.aborted) {
          setRows(data)
          setError(false)
        }
      } catch {
        if (!signal.aborted) setError(true)
      }
    }, query ? 180 : 0)
    return () => {
      window.clearTimeout(timer)
      controller.abort()
    }
  }, [query, current])

  return (
    <>
      <div className="search-field">
        <Search size={16} />
        <input aria-label="Search conversations" type="search" ref={input} value={query}
          placeholder="Search conversations" autoComplete="off" maxLength={32000}
          onChange={event => { setQuery(event.target.value); setRows(null) }} />
        {query && <button aria-label="Clear search" onClick={() => setQuery('')}><X size={14} /></button>}
      </div>
      <Button className="new-chat" onClick={() => { setQuery(''); navigate() }}>
        <Plus /> New conversation
      </Button>
      <h2>{query.trim() ? 'Search results' : 'Recent'}</h2>
      <div className="recent">
        {error ? <p role="alert">Could not load conversations.</p> : rows?.map(row => (
          <button key={row.id} className={row.message_id === current?.message_id ? 'current' : ''}
            aria-current={row.message_id === current?.message_id || undefined}
            title={row.title} onClick={() => navigate(row.message_id)}>
            {row.solved ? <CircleCheck aria-label="Solved" /> : <MessageSquare />}
            <span>{row.title}</span>
          </button>
        ))}
        {!error && rows?.length === 0 && query.trim() && <p>No matching conversations</p>}
      </div>
    </>
  )
}
