// Prototype question: can Meera inspect the evidence, rate and copy a reply in one workspace?
import { createRoot } from 'react-dom/client'
import { useEffect, useState, useRef } from 'react'
import {
  ArrowLeft,
  BookOpen,
  Check,
  ChevronDown,
  ChevronRight,
  CircleCheck,
  FlaskConical,
  House,
  LoaderCircle,
  LogOut,
  Menu,
  MessageSquare,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  Search,
  X,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { TooltipProvider } from '@/components/ui/tooltip'
import {
  DropdownMenu,
  DropdownMenuTrigger,
  DropdownMenuContent,
  DropdownMenuItem,
} from '@/components/ui/dropdown-menu'
import { Login } from './Login'
import {
  seed,
  createTurn,
  examples,
  library,
  missingInfo,
  total,
  type Turn,
  type Conversation,
  type SourcePreview,
  type Message,
} from './demo'
import { Composer, Examples, Modal, Sources, Tip, EvidenceIcon } from './controls'
import { Customer, PastTurn, Review } from './Review'
import './style.css'

function SourceText({ body, quote }: Pick<SourcePreview, 'body' | 'quote'>) {
  if (!quote?.trim()) return body
  const start = body.indexOf(quote)
  // Do not guess a passage when the quote is missing or appears more than once.
  if (start < 0 || start !== body.lastIndexOf(quote)) return body
  const end = start + quote.length
  return (
    <>
      {body.slice(0, start)}
      <mark>{body.slice(start, end)}</mark>
      {body.slice(end)}
    </>
  )
}

function Greeting() {
  const [hour, setHour] = useState(() => new Date().getHours())
  useEffect(() => {
    const timer = window.setInterval(() => setHour(new Date().getHours()), 60_000)
    return () => window.clearInterval(timer)
  }, [])
  return (
    <header className="welcome-heading">
      <h1>{hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening'}</h1>
      <p>Who are we helping today?</p>
    </header>
  )
}

function Activity({ chats, startedAt }: { chats: Conversation[]; startedAt: number }) {
  // The sample day already includes the drafts in Recent, but those have no ratings yet.
  const sample = { drafts: 24, averageSeconds: 3.8, positive: 11, rated: 12 }
  const turns = chats.flatMap((chat) => chat.turns)
  const drafts = turns.filter(
    (turn) => turn.created >= startedAt && turn.original && (turn.status === 'review' || turn.status === 'saved'),
  )
  const count = sample.drafts + drafts.length
  const seconds = sample.drafts * sample.averageSeconds + total(drafts.map((turn) => total(turn.seconds)))
  const rated = sample.rated + turns.filter((turn) => turn.rating).length
  const positive = sample.positive + turns.filter((turn) => turn.rating === 'up').length

  return (
    <dl className="activity" aria-label="Simulated activity today">
      <div>
        <dt>Drafts today</dt>
        <dd>{count}</dd>
      </div>
      <div>
        <dt>Avg. generation time</dt>
        <dd>{(seconds / count).toFixed(1)}s</dd>
      </div>
      <div title={`${positive} of ${rated} rated drafts received a thumbs up`}>
        <dt>Positive feedback</dt>
        <dd>{Math.round((100 * positive) / rated)}%</dd>
      </div>
    </dl>
  )
}
const shortTitle = (q: string) =>
  examples.find((e) => e[1] === q)?.[0] || (q.length > 46 ? q.slice(0, 45) + '…' : q)
type Pane = 'examples' | 'cards' | 'confirm' | 'library' | null

function Workspace({ logout }: { logout: () => void }) {
  const [startedAt] = useState(Date.now)
  const [chats, setChats] = useState(seed)
  const [active, select] = useState<string | null>(null)
  const [input, write] = useState('')
  const [short, setShort] = useState(false)
  const [collapsed, collapse] = useState(false)
  const [drawer, openDrawer] = useState(false)
  const [filter, setFilter] = useState('')
  const [pane, open] = useState<Pane>(null)
  const [source, inspect] = useState<SourcePreview | null>(null)
  const [loading, setLoading] = useState(false)
  const search = useRef<HTMLInputElement>(null)
  const pending = useRef<number | undefined>(undefined)
  const scroller = useRef<HTMLDivElement>(null)
  const current = useRef<HTMLDivElement>(null)
  const chat = chats.find((c) => c.id === active)
  const t = chat?.turns.at(-1)
  const filtered = chats.filter(
    (c) =>
      !filter.trim() ||
      [c.title, ...c.turns.map((turn) => turn.question)].some((s) =>
        s.toLowerCase().includes(filter.trim().toLowerCase()),
      ),
  )

  function update(id: string, values: Partial<Conversation>) {
    setChats((old) => old.map((c) => (c.id === id ? { ...c, ...values } : c)))
  }
  function patchTurn(id: string, change: Partial<Turn>) {
    setChats((old) =>
      old.map((c) =>
        c.turns.at(-1)?.id === id
          ? { ...c, turns: [...c.turns.slice(0, -1), { ...c.turns.at(-1)!, ...change }] }
          : c,
      ),
    )
  }
  function patch(change: Partial<Turn>) {
    if (t) patchTurn(t.id, change)
  }

  function navigate(id: string | null) {
    clearTimeout(pending.current)
    openDrawer(false)
    open(null)
    inspect(null)
    select(id)
    setLoading(!!id && active !== id)
    if (id) pending.current = window.setTimeout(() => setLoading(false), 300)
    else {
      setFilter('')
      write('')
    }
  }
  function find() {
    collapse(false)
    if (window.innerWidth <= 800) openDrawer(true)
    requestAnimationFrame(() => search.current?.focus())
  }
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' && !pane && !source) {
        e.preventDefault()
        find()
      }
      if (e.key === 'Escape') openDrawer(false)
    }
    document.addEventListener('keydown', key)
    return () => document.removeEventListener('keydown', key)
  }, [pane, source])
  useEffect(() => {
    if (!loading && scroller.current) {
      scroller.current.scrollTop = current.current?.offsetTop ? current.current.offsetTop - 24 : 0
    }
  }, [t?.id, loading, t?.status])

  function draft(retry = false) {
    const q = retry ? t!.question : (chat?.input ?? input).trim()
    if (!q || t?.status === 'working') return
    const turn = createTurn(q, retry ? undefined : t, retry, short)
    const c = chat ?? { id: crypto.randomUUID(), title: shortTitle(q), turns: [], input: '', solved: false }
    const next = {
      ...c,
      solved: false,
      input: '',
      turns: [...(retry ? c.turns.slice(0, -1) : c.turns), turn],
    }
    setChats((old) => [next, ...old.filter((x) => x.id !== next.id)])
    setFilter('')
    select(c.id)
    write('')
    function stage(n: number) {
      while (n < 4 && !turn.seconds[n]) n++
      if (n === 4) {
        patchTurn(turn.id, { status: 'review', stage: 4 })
        return
      }
      patchTurn(turn.id, { stage: n })
      window.setTimeout(() => {
        if (n === 1 && turn.scenario === 'searchError') patchTurn(turn.id, { status: 'error' })
        else stage(n + 1)
      }, turn.seconds[n] * 1000)
    }
    stage(0)
  }

  function save() {
    if (!t || missingInfo(t) || t.saving) return
    patch({ saving: true })
    window.setTimeout(() => {
      if (t.scenario === 'saveError' && !t.saveError) {
        patchTurn(t.id, { saveError: true, saving: false })
        return
      }
      const text = t.feedback.trim()
      if (/shorter|brief|concise/i.test(text)) setShort(true)
      const comments: Message[] = text
        ? [
            ...t.messages,
            {
              author: 'Meera',
              text,
              ratingReason: t.rating === 'down' && !t.messages.some((m) => m.ratingReason),
            },
          ]
        : t.messages
      patchTurn(t.id, {
        saving: false,
        saveError: false,
        status: 'saved',
        feedback: '',
        messages: comments,
        savedAt: Date.now(),
      })
    }, 580)
  }
  function pick(message: string) {
    open(null)
    openDrawer(false)
    if (chat && canContinue) update(chat.id, { input: message })
    else {
      navigate(null)
      write(message)
    }
    requestAnimationFrame(() => document.getElementById('customer-input')?.focus())
  }
  const canContinue =
    t?.status === 'saved' || (t?.status === 'review' && !t.original && t.scenario !== 'failed')
  const compose = (
    <Composer
      value={chat?.input ?? input}
      followup={!!chat}
      change={(s) => (chat ? update(chat.id, { input: s }) : write(s))}
      submit={() => draft()}
      showExamples={() => open('examples')}
    />
  )
  const evidenceButton = (
    <Button className="mobile-evidence" size="sm" variant="outline" onClick={() => open('cards')}>
      <BookOpen />
      Sources{t && t.stage >= 2 ? ' · ' + t.cards.length : ''}
    </Button>
  )

  return (
    <div className={'shell' + (collapsed ? ' collapsed' : '') + (drawer ? ' show-drawer' : '')}>
      {drawer && <button className="scrim" aria-label="Close sidebar" onClick={() => openDrawer(false)} />}
      <aside className="navigation" aria-label="Workspace navigation">
        <nav className="rail" aria-label="Shortcuts">
          <div className="dock">
            <img className="brand" alt="Larkline" src="/mark.svg" />
            <Tip label="Home">
              <button aria-label="Home" className={!chat ? 'selected' : ''} onClick={() => navigate(null)}>
                <House />
              </button>
            </Tip>
            <Tip label="Search conversations">
              <button aria-label="Find conversation" onClick={find}>
                <Search />
              </button>
            </Tip>
            <Tip label="Sample knowledge base">
              <button aria-label="Sample knowledge base" onClick={() => open('library')}>
                <BookOpen />
              </button>
            </Tip>
            <Tip label="Try an example">
              <button aria-label="Sample scenarios" onClick={() => open('examples')}>
                <FlaskConical />
              </button>
            </Tip>
          </div>
          {collapsed && (
            <Tip label="Expand sidebar">
              <button aria-label="Expand sidebar" className="rail-expand" onClick={() => collapse(false)}>
                <PanelLeftOpen />
              </button>
            </Tip>
          )}
          <Tip label="Log out">
            <button className="logout" aria-label="Log out" onClick={() => open('confirm')}>
              <LogOut />
            </button>
          </Tip>
        </nav>
        <div className="sidebar">
          <div className="sidebar-head">
            <strong>Vesper</strong>
            <Tip label="Collapse sidebar">
              <Button
                size="icon-sm"
                variant="ghost"
                aria-label="Collapse sidebar"
                onClick={() => {
                  collapse(true)
                  openDrawer(false)
                }}
              >
                <PanelLeftClose />
              </Button>
            </Tip>
          </div>
          <label className="search-field">
            <Search size={16} />
            <input
              ref={search}
              aria-label="Search conversations"
              placeholder="Search conversations"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            />
            {filter && (
              <button aria-label="Clear search" onClick={() => setFilter('')}>
                <X size={14} />
              </button>
            )}
          </label>
          <Button className="new-chat" onClick={() => navigate(null)}>
            <Plus />
            New conversation
          </Button>
          <h2>{filter ? 'Search results' : 'Recent'}</h2>
          <div className="recent">
            {filtered.map((c) => (
              <button
                key={c.id}
                className={c.id === active ? 'current' : ''}
                onClick={() => navigate(c.id)}
              >
                {c.solved ? (
                  <CircleCheck />
                ) : c.turns.at(-1)?.status === 'working' ? (
                  <LoaderCircle className="animate-spin" />
                ) : (
                  <MessageSquare />
                )}
                <span>{c.title}</span>
              </button>
            ))}
            {!filtered.length && <p>No matching conversations</p>}
          </div>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <button className="user">
                <span className="avatar">M</span>Meera
                <ChevronDown size={14} />
              </button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="start" className="user-menu">
              <DropdownMenuItem onSelect={() => open('examples')}>
                <FlaskConical />
                Try an example
              </DropdownMenuItem>
              <DropdownMenuItem onSelect={() => open('confirm')}>
                <LogOut />
                Log out
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </aside>

      <main className={'workspace' + (t ? ' in-chat' : '')}>
        <header className="chat-top">
          <Button
            className="mobile-nav"
            size="icon-sm"
            variant="ghost"
            aria-label="Open sidebar"
            onClick={() => openDrawer(true)}
          >
            <Menu />
          </Button>
          <strong>{chat?.title || 'Vesper'}</strong>
          {chat && canContinue && (
            <Button
              size="sm"
              variant="ghost"
              aria-pressed={chat.solved}
              className="solve"
              onClick={() => update(chat.id, { solved: !chat.solved })}
            >
              {chat.solved ? <CircleCheck /> : <Check />}
              {chat.solved ? 'Solved' : 'It is solved'}
            </Button>
          )}
          {t && evidenceButton}
        </header>
        {!t ? (
          <div className="welcome enter">
            <Greeting />
            {compose}
            <Activity chats={chats} startedAt={startedAt} />
          </div>
        ) : loading ? (
          <div className="loader" role="status">
            <LoaderCircle className="animate-spin" />
            Opening conversation…
          </div>
        ) : (
          <div className="conversation" key={chat!.id}>
            <div className="timeline" ref={scroller}>
              <div className="thread">
                {chat!.turns.slice(0, -1).map((p) => (
                  <PastTurn key={p.id} t={p} />
                ))}
                <div ref={current} className="turn" key={t.id}>
                  <Customer t={t} />
                  <Review
                    t={t}
                    inspect={inspect}
                    patch={patch}
                    save={save}
                    setShort={setShort}
                    retry={() => draft(true)}
                    reopen={() => {
                      patch({ status: 'review', savedAt: undefined })
                      update(chat!.id, { solved: false })
                    }}
                  />
                </div>
              </div>
              {canContinue && <div className="next-question">{compose}</div>}
            </div>
            <aside className="sources-panel">
              <Sources turn={t} inspect={inspect} />
            </aside>
          </div>
        )}
      </main>
      {source ? (
        <Modal title={source.title} description={source.source} close={() => inspect(null)}>
          <div className="excerpt">
            <span>
              <EvidenceIcon source={source} />
              {source.kind === 'Fact' ? 'Confirmed fact excerpt' : 'Sample ' + source.kind.toLowerCase()}
            </span>
            <p>
              <SourceText body={source.body} quote={source.quote} />
            </p>
          </div>
          <Button className="primary justify-self-end" onClick={() => inspect(null)}>
            {pane ? (
              <>
                <ArrowLeft />
                Back
              </>
            ) : (
              'Close source'
            )}
          </Button>
        </Modal>
      ) : (
        <>
          {pane === 'examples' && <Examples pick={pick} close={() => open(null)} />}
          {pane === 'library' && (
            <Modal
              title="Sample knowledge base"
              description="Open any of these sample sources to inspect its contents."
              close={() => open(null)}
            >
              <div className="library">
                {library.map((card) => (
                  <button key={card.title} onClick={() => inspect(card)}>
                    <EvidenceIcon source={card} />
                    {card.title}
                    <ChevronRight size={16} />
                  </button>
                ))}
              </div>
            </Modal>
          )}
          {pane === 'cards' && t && (
            <Modal
              title="Sources and timing"
              description="Evidence for the current message"
              close={() => open(null)}
            >
              <Sources turn={t} inspect={inspect} />
            </Modal>
          )}
          {pane === 'confirm' && (
            <Modal
              title="Log out of the demo?"
              description="This resets your local edits, conversations and feedback."
              close={() => open(null)}
            >
              <div className="flex justify-end gap-2">
                <Button variant="outline" onClick={() => open(null)}>
                  Cancel
                </Button>
                <Button className="primary" onClick={logout}>
                  Log out
                </Button>
              </div>
            </Modal>
          )}
        </>
      )}
    </div>
  )
}

function Prototype() {
  const [inside, enter] = useState(false)
  return (
    <TooltipProvider delayDuration={450}>
      {inside ? <Workspace logout={() => enter(false)} /> : <Login enter={() => enter(true)} />}
    </TooltipProvider>
  )
}

createRoot(document.getElementById('root')!).render(<Prototype />)
