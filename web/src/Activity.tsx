import { useEffect, useState } from 'react'

type Stats = { drafts: number; average_ms: number | null; positive: number; rated: number }

export function Activity() {
  const [stats, setStats] = useState<Stats>()
  const [today, setToday] = useState(() => new Date())
  useEffect(() => {
    const controller = new AbortController()
    const start = new Date(today)
    start.setHours(0, 0, 0, 0)
    const end = new Date(start)
    end.setDate(end.getDate() + 1)
    const midnight = window.setTimeout(() => setToday(new Date()), end.getTime() - Date.now())
    setStats(undefined)
    fetch('/api/activity', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ start, end }), signal: controller.signal,
    }).then(async response => {
      if (response.ok && !response.redirected) setStats(await response.json())
    }).catch(() => {})
    return () => {
      controller.abort()
      window.clearTimeout(midnight)
    }
  }, [today])
  return <dl className="activity" aria-label="Activity today">
    <div><dt>Drafts today</dt><dd>{stats?.drafts ?? '—'}</dd></div>
    <div><dt>Avg. generation time</dt>
      <dd>{stats?.average_ms == null ? '—' : (stats.average_ms / 1000).toFixed(1) + 's'}</dd></div>
    <div><dt>Positive feedback</dt>
      <dd>{stats?.rated ? Math.round(100 * stats.positive / stats.rated) + '%' : '—'}</dd></div>
  </dl>
}
