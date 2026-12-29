import { useState, type FormEvent } from 'react'
import { LockKeyhole, LoaderCircle } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'

function Circuit({ side }: { side: string }) {
  return (
    <div aria-hidden className={'circuit ' + side}>
      <div className="connector">
        {[0, 1, 2].map((i) => (
          <i key={i} />
        ))}
        <div className="chip">
          {Array.from({ length: 42 }, (_, i) => (
            <b
              key={i}
              style={{
                left: 7 + ((i * 71) % 87) + '%',
                top: 16 + ((i * 37) % 68) + '%',
                opacity: 0.09 + (i % 5) * 0.08,
              }}
            />
          ))}
        </div>
      </div>
      <div className="wire">
        <span />
        <svg preserveAspectRatio="none" viewBox="0 0 152 122">
          <path
            vectorEffect="non-scaling-stroke"
            d="M0 1 H62 L110 49 L152 121"
            fill="none"
            stroke="currentColor"
          />
        </svg>
      </div>
    </div>
  )
}

export function Login() {
  const [input, setInput] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (busy) return
    setBusy(true)
    setError('')
    try {
      const result = await fetch('/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ passcode: input }),
      })
      if (result.status === 204) return window.location.replace('/')
      setError(result.status === 401 ? 'Wrong passcode' : 'Sign in unavailable. Try again later.')
    } catch {
      setError('Could not connect. Try again.')
    }
    setInput('')
    setBusy(false)
  }
  return (
    <main className="login-screen">
      {['nw', 'ne', 'sw', 'se'].map((side) => (
        <Circuit key={side} side={side} />
      ))}
      <div className="login-wrap">
        <form className="login-card" onSubmit={submit} aria-label="Sign in" autoComplete="off">
          <div className="emblem">
            <span />
            <div>
              <img src="/mark.svg" alt="Larkline" />
            </div>
            <span />
          </div>
          <h1>Welcome Back</h1>
          <label className="code-field">
            <LockKeyhole size={18} strokeWidth={1.65} />
            <Input
              aria-label="Passcode"
              placeholder="Passcode"
              type="password"
              autoComplete="off"
              value={input}
              disabled={busy}
              aria-invalid={!!error}
              onChange={(e) => {
                setError('')
                setInput(e.target.value)
              }}
            />
          </label>
          {!!error && <p role="alert">{error}</p>}
          <Button className="login-submit" type="submit" disabled={busy}>
            {busy ? (
              <>
                <LoaderCircle className="animate-spin" />
                Checking…
              </>
            ) : (
              'Login'
            )}
          </Button>
        </form>
      </div>
    </main>
  )
}
