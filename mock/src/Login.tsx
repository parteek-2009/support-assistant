import { useState, type FormEvent } from 'react'
import { LockKeyhole, LoaderCircle, Check } from 'lucide-react'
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

export function Login({ enter }: { enter: () => void }) {
  const [input, setInput] = useState('')
  const [step, setStep] = useState<'empty' | 'error' | 'loading' | 'ready'>('empty')
  const busy = step === 'loading' || step === 'ready'
  function submit(e: FormEvent) {
    e.preventDefault()
    if (busy) return
    const valid = /^\d{4}$/.test(input)
    setStep('loading')
    setTimeout(() => {
      setInput('')
      if (!valid) {
        setStep('error')
        return
      }
      setStep('ready')
      setTimeout(enter, 360)
    }, 550)
  }
  return (
    <main className="login-screen">
      {['nw', 'ne', 'sw', 'se'].map((side) => (
        <Circuit key={side} side={side} />
      ))}
      <div className="login-wrap">
        <form className="login-card" onSubmit={submit} aria-label="Demo sign in" autoComplete="off">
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
              inputMode="numeric"
              autoComplete="off"
              maxLength={4}
              value={input}
              disabled={busy}
              aria-invalid={step === 'error'}
              aria-describedby="demo-hint"
              onChange={(e) => {
                setStep('empty')
                setInput(e.target.value)
              }}
            />
          </label>
          {step === 'error' && <p role="alert">Wrong passcode</p>}
          <Button className="login-submit" type="submit" disabled={busy}>
            {step === 'loading' ? (
              <>
                <LoaderCircle className="animate-spin" />
                Checking…
              </>
            ) : step === 'ready' ? (
              <>
                <Check />
                Signed in
              </>
            ) : (
              'Login'
            )}
          </Button>
        </form>
        <div id="demo-hint" className="demo-hint">
          <span>Demo · Any 4 digits</span>
          <button
            type="button"
            disabled={busy}
            onClick={() => {
              setInput(String(Math.floor(1000 + Math.random() * 9000)))
              setStep('empty')
            }}
          >
            Autofill
          </button>
        </div>
      </div>
    </main>
  )
}
