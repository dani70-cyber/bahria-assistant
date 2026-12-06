import { useEffect, useState } from 'react'
import './App.css'
import Assistant from './pages/Assistant'
import History from './pages/History'
import About from './pages/About'
import Documents from './pages/Documents'
import { useChat } from './hooks/useChat'
import { useSpeech } from './hooks/useSpeech'
import { useVoice } from './hooks/useVoice'

const NAV = [
  { id: 'assistant', label: 'Assistant', icon: '◉' },
  { id: 'documents', label: 'Documents', icon: '▤' },
  { id: 'history', label: 'History', icon: '◷' },
  { id: 'about', label: 'About', icon: 'ⓘ' },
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
  const [now, setNow] = useState(new Date())
  const [online, setOnline] = useState(null)
  const [mode, setMode] = useState('docs')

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

  return (
    <div className="shell">
      <aside className={`sidebar ${collapsed ? 'collapsed' : ''}`}>
        <div className="brand">
          <span className="brand-mark">BU</span>
          {!collapsed && <span className="brand-name">BUAi</span>}
        </div>

        <nav>
          {NAV.map(n => (
            <button
              key={n.id}
              className={`nav-item ${page === n.id ? 'active' : ''}`}
              onClick={() => setPage(n.id)}
              title={n.label}
              aria-current={page === n.id ? 'page' : undefined}
            >
              <span className="nav-icon">{n.icon}</span>
              {!collapsed && <span>{n.label}</span>}
            </button>
          ))}
        </nav>

        <div className="sidebar-foot">
          <div className="status-card">
            <span className={`dot ${online === null ? 'wait' : online ? 'on' : 'off'}`} />
            {!collapsed && (
              <span>{online === null ? 'Checking...' : online ? 'Backend online' : 'Backend offline'}</span>
            )}
          </div>
          <button
            className="collapse-btn"
            onClick={() => setCollapsed(c => !c)}
            aria-label="Toggle sidebar"
          >
            {collapsed ? '»' : '«'}
          </button>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <h1>{greeting(now)}, Daniyal</h1>
            <p className="muted">
              {now.toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}
            </p>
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