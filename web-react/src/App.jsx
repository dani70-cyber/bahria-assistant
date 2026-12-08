import { useEffect, useState } from 'react'
import './App.css'
import Assistant from './pages/Assistant'
import Documents from './pages/Documents'
import History from './pages/History'
import About from './pages/About'
import { useChat } from './hooks/useChat'
import { useSpeech } from './hooks/useSpeech'
import { useVoice } from './hooks/useVoice'
import BootSequence from './components/BootSequence'

const NAV = [
  { id: 'assistant', label: 'Assistant', icon: '\u25C9' },
  { id: 'documents', label: 'Documents', icon: '\u25A4' },
  { id: 'history', label: 'History', icon: '\u25F7' },
  { id: 'about', label: 'About', icon: '\u24D8' },
]

function greeting(d) {
  const h = d.getHours()
  if (h < 12) return 'Good morning'
  if (h < 18) return 'Good afternoon'
  return 'Good evening'
}

export default function App() {
  const [page, setPage] = useState('assistant')
  const [collapsed, setCollapsed] = useState(false)
  const [navOpen, setNavOpen] = useState(false)
  const [now, setNow] = useState(new Date())
  const [online, setOnline] = useState(null)
  const [mode, setMode] = useState('docs')
  const [booting, setBooting] = useState(true)

  const chat = useChat(mode)
  const speech = useSpeech()
  const voice = useVoice()

  // AI core ki state: sirf asli events se (koi random timer nahi)
  const coreState =
    online === false ? 'disconnected'
      : chat.errorFlash ? 'error'
        : voice.listening ? 'listening'
          : speech.speakingId !== null ? 'speaking'
            : chat.busy ? 'processing'
              : chat.revealing ? 'responding'
                : 'idle'

  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 1000)
    return () => clearInterval(t)
  }, [])

  useEffect(() => {
    let alive = true
    const check = () =>
      fetch('/health')
        .then(r => alive && setOnline(r.ok))
        .catch(() => alive && setOnline(false))
    check()
    const t = setInterval(check, 10000)
    return () => { alive = false; clearInterval(t) }
  }, [])

  // Mobile drawer: Escape se band
  useEffect(() => {
    if (!navOpen) return
    const k = e => { if (e.key === 'Escape') setNavOpen(false) }
    window.addEventListener('keydown', k)
    return () => window.removeEventListener('keydown', k)
  }, [navOpen])

  const go = id => { setPage(id); setNavOpen(false) }

  return (
    <div className="shell">
      {booting && <BootSequence online={online} onDone={() => setBooting(false)} />}
      <aside className={`sidebar${collapsed ? ' collapsed' : ''}${navOpen ? ' open' : ''}`}>
        <div className="brand">
          <span className="brand-mark">BU</span>
          <span className="brand-name">BUAi</span>
          <button className="nav-close" onClick={() => setNavOpen(false)} aria-label="Close menu">{'\u00D7'}</button>
        </div>

        <nav>
          {NAV.map(n => (
            <button
              key={n.id}
              className={`nav-item ${page === n.id ? 'active' : ''}`}
              onClick={() => go(n.id)}
              title={n.label}
              aria-current={page === n.id ? 'page' : undefined}
            >
              <span className="nav-icon">{n.icon}</span>
              <span className="nav-label">{n.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-foot">
          <div className="status-card">
            <span className={`dot ${online === null ? 'wait' : online ? 'on' : 'off'}`} />
            <span className="status-text">
              {online === null ? 'Checking...' : online ? 'Backend online' : 'Backend offline'}
            </span>
          </div>
          <button
            className="collapse-btn"
            onClick={() => setCollapsed(c => !c)}
            aria-label="Toggle sidebar"
          >
            {collapsed ? '\u00BB' : '\u00AB'}
          </button>
        </div>
      </aside>

      {navOpen && <div className="scrim nav-scrim" onClick={() => setNavOpen(false)} />}

      <main className="main">
        <header className="topbar">
          <div className="topbar-l">
            <button
              className="menu-btn"
              onClick={() => setNavOpen(true)}
              aria-label="Open menu"
              aria-expanded={navOpen}
            >{'\u2630'}</button>
            <div className="greet">
              <h1>{greeting(now)}, Gentleman!</h1>
              <p className="muted">
                {now.toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}
              </p>
            </div>
          </div>
          <div className="clock">{now.toLocaleTimeString()}</div>
        </header>

        <section className={`content ${page === 'assistant' ? 'no-scroll' : ''}`} key={page}>
          <div className="page-enter">
            {page === 'assistant' && (
              <Assistant
                chat={chat}
                speech={speech}
                voice={voice}
                mode={mode}
                setMode={setMode}
                coreState={coreState}
                online={online}
              />
            )}
            {page === 'history' && (
              <History
                onOpen={c => {
                  speech.stop()
                  const ok = chat.open(c)
                  if (ok) setPage('assistant')
                  return ok
                }}
                onDelete={id => {
                  if (chat.currentId() === id) { speech.stop(); chat.clear() }
                }}
              />
            )}
            {page === 'about' && <About />}
            {page === 'documents' && <Documents />}
          </div>
        </section>
      </main>
    </div>
  )
}