import { useCallback, useEffect, useRef, useState } from 'react'
import './BootSequence.css'

const LINES = ['INITIALIZING INTERFACE', 'LOADING ASSISTANT CORE', 'LINKING KNOWLEDGE BASE']
const STEP = 350
const GREET_START = STEP * LINES.length + 100
const BAR_MS = GREET_START + 3200
const FADE = 450
const MAX_SPEAK_MS = 7000
const BLOCK_WAIT_MS = 4000

function greetingFor(online) {
    const g1 = 'At your service, sir.'
    if (online === true) return [g1, 'We are online and ready.']
    if (online === false) return [g1, 'Backend is offline.']
    return [g1, 'Systems are starting.']
}

function pickVoice() {
    const vs = window.speechSynthesis.getVoices()
    const en = vs.filter((v) => /^en[-_]/i.test(v.lang))
    return (
        en.find((v) => /UK English Male|Ryan|George|Daniel/i.test(v.name)) ||
        en.find((v) => /Male|David|Guy|Mark|Alex/i.test(v.name)) ||
        en.find((v) => /^en-GB/i.test(v.lang)) ||
        en[0] ||
        null
    )
}

export default function BootSequence({ onDone, online }) {
    const [shown, setShown] = useState(0)
    const [greet, setGreet] = useState(null)
    const [blocked, setBlocked] = useState(false)
    const [leaving, setLeaving] = useState(false)

    const timers = useRef([])
    const watchRef = useRef(null)
    const waitRef = useRef(null)
    const leavingRef = useRef(false)
    const startedRef = useRef(false)
    const blockedRef = useRef(false)
    const textRef = useRef('')
    const doneRef = useRef(onDone)
    const onlineRef = useRef(online)
    doneRef.current = onDone
    onlineRef.current = online

    const finish = useCallback((fast) => {
        if (leavingRef.current) return
        leavingRef.current = true
        timers.current.forEach(clearTimeout)
        timers.current = []
        clearTimeout(watchRef.current)
        clearTimeout(waitRef.current)
        if (window.speechSynthesis) window.speechSynthesis.cancel()
        setLeaving(true)
        timers.current.push(setTimeout(() => doneRef.current(), fast ? 250 : FADE))
    }, [])

    const markBlocked = useCallback(() => {
        if (leavingRef.current || startedRef.current) return
        blockedRef.current = true
        setBlocked(true)
        window.speechSynthesis.cancel()
        clearTimeout(waitRef.current)
        waitRef.current = setTimeout(() => finish(false), BLOCK_WAIT_MS)
    }, [finish])

    const speak = useCallback(
        (text) => {
            const synth = window.speechSynthesis
            if (!synth || typeof SpeechSynthesisUtterance === 'undefined') {
                timers.current.push(setTimeout(() => finish(false), 1800))
                return
            }
            synth.cancel()
            const u = new SpeechSynthesisUtterance(text)
            const v = pickVoice()
            if (v) {
                u.voice = v
                u.lang = v.lang
            } else {
                u.lang = 'en-US'
            }
            u.rate = 0.95
            u.pitch = 0.85
            startedRef.current = false
            u.onstart = () => {
                startedRef.current = true
                blockedRef.current = false
                setBlocked(false)
                clearTimeout(watchRef.current)
                clearTimeout(waitRef.current)
            }
            u.onend = () => {
                timers.current.push(setTimeout(() => finish(false), 450))
            }
            u.onerror = (e) => {
                if (leavingRef.current) return
                if (e.error === 'interrupted' || e.error === 'canceled') return
                markBlocked()
            }
            synth.speak(u)
            clearTimeout(watchRef.current)
            watchRef.current = setTimeout(() => {
                if (!startedRef.current) markBlocked()
            }, 1000)
            timers.current.push(setTimeout(() => finish(false), MAX_SPEAK_MS))
        },
        [finish, markBlocked]
    )

    useEffect(() => {
        if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
            doneRef.current()
            return
        }
        leavingRef.current = false

        LINES.forEach((_, i) => {
            timers.current.push(setTimeout(() => setShown(i + 1), STEP * (i + 1)))
        })

        timers.current.push(
            setTimeout(() => {
                const lines = greetingFor(onlineRef.current)
                textRef.current = lines.join(' ')
                setGreet(lines)
                speak(textRef.current)
            }, GREET_START)
        )

        const onInteract = () => {
            if (blockedRef.current && !startedRef.current) {
                blockedRef.current = false
                setBlocked(false)
                clearTimeout(waitRef.current)
                speak(textRef.current)
                return
            }
            finish(true)
        }
        window.addEventListener('keydown', onInteract)
        window.addEventListener('pointerdown', onInteract)
        return () => {
            window.removeEventListener('keydown', onInteract)
            window.removeEventListener('pointerdown', onInteract)
            timers.current.forEach(clearTimeout)
            timers.current = []
            clearTimeout(watchRef.current)
            clearTimeout(waitRef.current)
            if (window.speechSynthesis) window.speechSynthesis.cancel()
        }
    }, [finish, speak])

    const ticks = []
    for (let i = 0; i < 60; i++) {
        const a = (i / 60) * Math.PI * 2
        const long = i % 5 === 0
        const r1 = 150
        const r2 = long ? 138 : 143
        ticks.push(
            <line
                key={i}
                x1={200 + Math.cos(a) * r1}
                y1={200 + Math.sin(a) * r1}
                x2={200 + Math.cos(a) * r2}
                y2={200 + Math.sin(a) * r2}
            />
        )
    }

    return (
        <div
            className={`boot${leaving ? ' leaving' : ''}`}
            style={{ '--boot-dur': `${BAR_MS}ms` }}
            role="presentation"
        >
            <div className="boot-half top" />
            <div className="boot-half bottom" />

            <span className="boot-corner tl" />
            <span className="boot-corner tr" />
            <span className="boot-corner bl" />
            <span className="boot-corner br" />
            <div className="boot-scan" />

            <div className="boot-stack">
                <div className="boot-hud">
                    <svg className="boot-svg" viewBox="0 0 400 400" aria-hidden="true">
                        <circle className="ring draw" cx="200" cy="200" r="185" pathLength="1" />
                        <g className="ring-ticks spin-slow">{ticks}</g>
                        <circle className="ring dash spin-rev" cx="200" cy="200" r="118" />
                        <circle className="ring arc spin" cx="200" cy="200" r="96" pathLength="1" />
                        <circle className="ring draw thin" cx="200" cy="200" r="64" pathLength="1" />
                        <circle className="core" cx="200" cy="200" r="10" />
                    </svg>
                    <div className="boot-title">
                        <strong>BUAi</strong>
                        <span>2.0</span>
                    </div>
                </div>

                <ul className="boot-log">
                    {LINES.slice(0, shown).map((t, i) => (
                        <li key={t} className={i === shown - 1 ? 'now' : ''}>
                            <span>&gt;</span> {t}
                        </li>
                    ))}
                </ul>

                <div className="boot-greet" aria-live="polite">
                    <div className="g1 in">{greet ? greet[0] : ''}</div>
                    <div className="g2 in">{greet ? greet[1] : ''}</div>
                </div>

                {blocked && <div className="boot-voice-hint">Click anywhere to activate voice</div>}

                <div className="boot-bar"><span /></div>
                <div className="boot-skip">click or press any key to skip</div>
            </div>
        </div>
    )
}