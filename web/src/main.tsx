import { createRoot } from 'react-dom/client'
import { useEffect, useState, type ReactNode } from 'react'
import { ChevronDown, LogOut, Menu, PanelLeftClose, PanelLeftOpen } from 'lucide-react'
import { Textarea } from '@/components/ui/textarea'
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

function Composer() {
  return (
    <div className="composer-wrap">
      <div className="composer">
        <Textarea
          id="customer-input"
          aria-label="Customer message"
          placeholder="Paste the customer’s message here…"
          autoComplete="off"
        />
      </div>
    </div>
  )
}

function Workspace() {
  const [collapsed, collapse] = useState(false)
  const [drawer, openDrawer] = useState(false)
  const [failed, setFailed] = useState(false)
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

      <main className="workspace">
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
          <strong>Vesper</strong>
        </header>
        <div className="welcome enter">
          <Greeting />
          <Composer />
          {failed && <p role="alert">Could not log out. Please try again.</p>}
        </div>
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
