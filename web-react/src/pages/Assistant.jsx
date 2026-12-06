import { useEffect, useRef, useState } from 'react'
import Welcome from '../components/Welcome'
import Message from '../components/Message'
import AICore from '../components/AICore'
import KnowledgeCard from '../components/KnowledgeCard'
import { useStats } from '../hooks/useStats'
import './Assistant.css'

const TITLES = { docs: 'Official documents assistant', general: 'General assistant' }
const HOLDERS = {
    docs: 'Type your question...',
    general: 'Ask me anything (general knowledge)...',
}
const STATES = ['idle', 'listening', 'processing', 'responding', 'speaking', 'error', 'disconnected']

export default function Assistant({ chat, speech, voice, mode, setMode, coreState, online }) {
    const [input, setInput] = useState('')
    const [preview, setPreview] = useState(null) // dev: core ki states dekhne ke liye
    const [fakePulse, setFakePulse] = useState(0)
    const [panel, setPanel] = useState(false)

    useEffect(() => {
        if (!panel) return
        const k = e => { if (e.key === 'Escape') setPanel(false) }
        window.addEventListener('keydown', k)
        return () => window.removeEventListener('keydown', k)
    }, [panel])
    const endRef = useRef(null)
    const { messages, busy, stats } = chat
    const kb = useStats(online)

    useEffect(() => {
        endRef.current?.scrollIntoView({ block: 'end' })
    }, [messages, busy])

    // Sirf PREVIEW mein nakli pulses (live mein asli lafz/mic events chalte hain)
    useEffect(() => {
        if (preview !== 'speaking' && preview !== 'listening') return
        const t = setInterval(() => setFakePulse(p => p + 1), 450)
        return () => clearInterval(t)
    }, [preview])

    // Sawal bhejo; jawab aane par bolo (agar voice sawal ho ya "Spoken replies" ON ho)
    const run = (text, regenId = null, replyLang = null, speakAlways = false) => {
        speech.stop()
        chat.send(text, regenId, replyLang).then(res => {
            if (res && (speakAlways || speech.spokenOn)) speech.speak(res.id, res.text, res.lang)
        })
    }

    const ask = q => run(q)
    const askVoice = (text, langCode) => run(text, null, langCode === 'UR' ? 'Roman Urdu' : null, true)

    const submit = e => {
        e.preventDefault()
        if (busy || voice.listening || input.trim().length < 2) return
        ask(input)
        setInput('')
    }

    const toggleMic = () => {
        if (voice.listening) { voice.stop(); return }
        if (busy) return
        speech.stop()
        voice.start(askVoice)
    }

    const lastBotId = [...messages].reverse().find(m => m.role === 'bot' && !m.err)?.id
    const avg = stats.count ? stats.totalSec / stats.count : null
    const shown = preview ?? coreState
    const pulse = preview ? fakePulse : shown === 'listening' ? voice.micPulse : speech.pulse

    return (
        <div className="assist">
            <section className="chat">
                <div className="chat-head">
                    <div className="chat-title">
                        <small>ASK ANYTHING</small>
                        <b>{TITLES[mode]}</b>
                    </div>
                    <div className="chat-tools">
                        <div className="seg" role="group" aria-label="Answer mode">
                            <button className={mode === 'docs' ? 'on' : ''} disabled={busy || voice.listening} onClick={() => setMode('docs')}>OFFICIAL DOCS</button>
                            <button className={mode === 'general' ? 'on' : ''} disabled={busy || voice.listening} onClick={() => setMode('general')}>GENERAL CHAT</button>
                        </div>
                        <button className="ghost panel-btn" onClick={() => setPanel(true)} aria-expanded={panel}>PANEL</button>
                        <button className="ghost" onClick={() => { speech.stop(); chat.clear() }}>CLEAR CHAT</button>
                    </div>
                </div>

                <div className="messages" aria-live="polite">
                    {messages.length === 0 && !busy && <Welcome mode={mode} onPick={ask} />}

                    {messages.map(m => (
                        <Message
                            key={m.id}
                            m={m}
                            canRegen={!busy && m.id === lastBotId}
                            speaking={speech.speakingId === m.id}
                            speechOk={speech.supported}
                            onSpeak={x => speech.speak(x.id, x.text, x.lang)}
                            onStop={speech.stop}
                            onRegen={x => run(x.question, x.id, x.replyLang)}
                            onRetry={x => run(x.retry, x.id, x.replyLang)}
                            onRate={chat.rate}
                        />
                    ))}

                    {busy && (
                        <div className="msg bot" aria-label="Loading answer">
                            <div className="bubble skel">
                                <i style={{ width: '92%' }} /><i style={{ width: '78%' }} /><i style={{ width: '54%' }} />
                            </div>
                        </div>
                    )}
                    <div ref={endRef} />
                </div>

                {voice.error && <div className="voice-note" role="alert">{voice.error}</div>}

                <form className="composer" onSubmit={submit}>
                    <button
                        type="button"
                        className={`mic ${voice.listening ? 'live' : ''}`}
                        onClick={toggleMic}
                        disabled={busy}
                        aria-pressed={voice.listening}
                        aria-label={voice.listening ? 'Stop listening' : 'Start voice input'}
                        title={voice.listening ? 'Stop listening' : 'Speak your question'}
                    >🎙</button>
                    <button
                        type="button"
                        className="vlang"
                        onClick={voice.toggleLang}
                        disabled={voice.listening}
                        title="Voice input language (EN = English, UR = Urdu)"
                        aria-label="Voice input language"
                    >{voice.lang}</button>
                    <input
                        value={voice.listening ? voice.interim : input}
                        readOnly={voice.listening}
                        onChange={e => setInput(e.target.value)}
                        placeholder={
                            voice.listening ? 'Listening... speak now'
                                : online === false ? 'Backend offline. Start uvicorn first.'
                                    : HOLDERS[mode]
                        }
                        maxLength={500}
                        autoComplete="off"
                        aria-label="Your question"
                    />
                    <button className="send" disabled={busy || voice.listening || input.trim().length < 2} aria-label="Send question">➜</button>
                </form>
            </section>

            <aside className={'side' + (panel ? ' open' : '')}>
                <button className="ghost side-close" onClick={() => setPanel(false)}>CLOSE</button>
                <AICore state={shown} pulse={pulse} mode={mode} preview={preview !== null} />

                <details className="preview">
                    <summary>Preview core states (dev)</summary>
                    <div className="preview-btns">
                        <button className={preview === null ? 'on' : ''} onClick={() => setPreview(null)}>LIVE</button>
                        {STATES.map(s => (
                            <button key={s} className={preview === s ? 'on' : ''} onClick={() => setPreview(s)}>{s.toUpperCase()}</button>
                        ))}
                    </div>
                </details>

                <div className="side-card">
                    <small>VOICE</small>
                    <div className="row"><span>Speech input</span><b>{voice.supported ? 'Supported' : 'Not supported'}</b></div>
                    <div className="row"><span>Speech output</span><b>{speech.supported ? 'Supported' : 'Not supported'}</b></div>
                    <label className="switch-row">
                        <span>Spoken replies</span>
                        <input type="checkbox" checked={speech.spokenOn} onChange={speech.toggleSpoken} disabled={!speech.supported} />
                    </label>
                    <select
                        className="vsel"
                        value={speech.activeVoice}
                        onChange={e => speech.setVoice(e.target.value)}
                        disabled={!speech.voices.length}
                        aria-label="English voice"
                        title="English voice for spoken replies"
                    >
                        {speech.voices.length === 0 && <option>No English voices found</option>}
                        {speech.voices.map(v => (
                            <option key={v.name} value={v.name}>{v.name.replace(/^Microsoft /, '')} ({v.lang})</option>
                        ))}
                    </select>
                </div>

                <div className="side-card">
                    <small>SESSION</small>
                    <div className="row"><span>Questions</span><b>{stats.count}</b></div>
                    <div className="row"><span>Avg response</span><b>{avg === null ? '—' : avg.toFixed(1) + 's'}</b></div>
                    <div className="meter"><i style={{ width: `${avg === null ? 0 : Math.min((avg / 15) * 100, 100)}%` }} /></div>
                </div>

                <KnowledgeCard kb={kb} />
            </aside>
            {panel && <div className="scrim side-scrim" onClick={() => setPanel(false)} />}
        </div>
    )
}