import { createRoot } from 'react-dom/client'
import { useEffect, useReducer, useRef, useState, type ReactNode } from 'react'
import { ChevronDown, House, LogOut, Menu, PanelLeftClose, PanelLeftOpen, Search } from 'lucide-react'
import { DraftWorkspace } from './Workspace'
import { History, type Active } from './History'
import { TooltipProvider, Tooltip, TooltipTrigger, TooltipContent } from '@/components/ui/tooltip'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuTrigger,
  DropdownMenuContent,
  DropdownMenuItem,
} from '@/components/ui/dropdown-menu'
import { Login } from './Login'
import './style.css'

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

export function Tip({ label, children }: { label: string; children: ReactNode }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>{children}</TooltipTrigger>
      <TooltipContent sideOffset={6}>{label}</TooltipContent>
    </Tooltip>
  )
}

function Workspace() {
  const [collapsed, collapse] = useState(false)
  const [drawer, openDrawer] = useState(false)
  const [failed, setFailed] = useState(false)
  const [current, setCurrent] = useState<Active>(null)
  const [revision, refreshHistory] = useReducer((value: number) => value + 1, 0)
  const [visit, setVisit] = useState(0)
  const search = useRef<HTMLInputElement>(null)
  function navigate(id?: string) {
    openDrawer(false)
    if (id && id === current?.message_id) return
    history.replaceState(null, '', id ? '/replies/' + id : '/')
    setVisit(value => value + 1)
  }
  function find() {
    collapse(false)
    if (window.innerWidth <= 800) openDrawer(true)
    requestAnimationFrame(() => search.current?.focus())
  }
  useEffect(() => {
    function shortcuts(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault()
        find()
      }
      if (event.key === 'Escape') openDrawer(false)
    }
    document.addEventListener('keydown', shortcuts)
    return () => document.removeEventListener('keydown', shortcuts)
  }, [])
  async function logout() {
    const response = await fetch('/logout', { method: 'POST' }).catch(() => null)
    if (response?.status === 204) window.location.replace('/login')
    else setFailed(true)
  }

  return (
    <div className={'shell' + (collapsed ? ' collapsed' : '') + (drawer ? ' show-drawer' : '')}>
      {drawer && <button className="scrim" aria-label="Close sidebar" onClick={() => openDrawer(false)} />}
      <aside className="navigation" aria-label="Workspace navigation">
        <nav className="rail" aria-label="Shortcuts">
          <div className="dock">
            <img className="brand" alt="Larkline" src="/mark.svg" />
            <Tip label="Home">
              <button aria-label="Home" className={!current ? 'selected' : ''} onClick={() => navigate()}>
                <House />
              </button>
            </Tip>
            <Tip label="Search conversations">
              <button aria-label="Search conversations" onClick={find}><Search /></button>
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
            <button className="logout" aria-label="Log out" onClick={logout}>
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
          <History current={current} revision={revision} navigate={navigate} input={search} />
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <button className="user">
                <span className="avatar">M</span>Meera
                <ChevronDown size={14} />
              </button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="start" className="user-menu">
              <DropdownMenuItem onSelect={logout}>
                <LogOut />
                Log out
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </aside>

      <main className={'workspace' + (current ? ' in-chat' : '')}>
        <DraftWorkspace key={visit} onCurrent={setCurrent} refreshHistory={refreshHistory} menu={
          <Button className="mobile-nav" size="icon-sm" variant="ghost"
            aria-label="Open sidebar" onClick={() => openDrawer(true)}><Menu /></Button>
        }>
          <Greeting />
        </DraftWorkspace>
        {failed && <p role="alert">Could not log out. Please try again.</p>}
      </main>
    </div>
  )
}

window.addEventListener('pageshow', (event) => {
  if (event.persisted) window.location.reload()
})

createRoot(document.getElementById('root')!).render(
  <TooltipProvider>
    {location.pathname === '/login' ? <Login /> : <Workspace />}
  </TooltipProvider>,
)
