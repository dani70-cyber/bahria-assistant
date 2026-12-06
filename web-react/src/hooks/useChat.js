import { useCallback, useEffect, useRef, useState } from 'react'
import { toUnits } from '../lib/text'
import { saveConv } from '../lib/history'

export function useChat(mode) {
    const [messages, setMessages] = useState([])
    const [busy, setBusy] = useState(false)
    const [revealing, setRevealing] = useState(false)
    const [errorFlash, setErrorFlash] = useState(false)
    const [stats, setStats] = useState({ count: 0, totalSec: 0 })

    const nextId = useRef(1)
    const busyRef = useRef(false)
    const epoch = useRef(0)
    const revealTimer = useRef(null)
    const flashTimer = useRef(null)
    const convId = useRef(null)
    const skipSave = useRef(false)

    useEffect(() => () => {
        clearInterval(revealTimer.current)
        clearTimeout(flashTimer.current)
    }, [])

    // Jab jawab mukammal ho jaye to conversation browser mein save (sirf is browser mein)
    useEffect(() => {
        if (skipSave.current) { skipSave.current = false; return }
        if (busy || revealing || messages.length === 0) return
        const clean = messages.filter(m => !m.err)
        const firstQ = clean.find(m => m.role === 'user')
        if (!firstQ) return
        if (!convId.current) convId.current = 'c' + Date.now()
        saveConv({
            id: convId.current,
            title: firstQ.text.slice(0, 70),
            t: Date.now(),
            messages: clean.map(m => ({
                role: m.role, text: m.text, lang: m.lang, mode: m.mode,
                question: m.question, replyLang: m.replyLang, liked: m.liked ?? null,
            })),
        })
    }, [messages, busy, revealing])

    const send = useCallback(async (raw, regenId = null, replyLang = null) => {
        const text = String(raw || '').trim()
        if (busyRef.current || text.length < 2) return null
        busyRef.current = true
        setBusy(true)
        const ep = epoch.current
        let result = null

        if (regenId !== null) setMessages(ms => ms.filter(m => m.id !== regenId))
        else setMessages(ms => [...ms, { id: nextId.current++, role: 'user', text }])

        const fail = msg => {
            setMessages(ms => [...ms, { id: nextId.current++, role: 'bot', err: true, text: msg, retry: text, replyLang }])
            setErrorFlash(true)
            clearTimeout(flashTimer.current)
            flashTimer.current = setTimeout(() => setErrorFlash(false), 2500)
        }

        const askedMode = mode
        try {
            const r = await fetch('/ask', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    question: text, k: 5, mode: askedMode,
                    ...(replyLang ? { reply_language: replyLang } : {}),
                }),
            })
            if (ep !== epoch.current) return null
            if (r.status === 422) fail('Your question must be between 2 and 500 characters.')
            else if (!r.ok) {
                const alive = await fetch('/health').then(h => h.ok).catch(() => false)
                fail(alive ? 'The server returned an error. Please try again shortly.' : 'Could not reach the server. Make sure uvicorn is running.')
            }
            else {
                const d = await r.json()
                if (ep !== epoch.current) return null
                const answer = String(d.answer || '')
                const total = toUnits(answer).length
                const msg = {
                    id: nextId.current++, role: 'bot', text: answer, lang: d.language, mode: askedMode,
                    question: text, replyLang, shown: 0, total, liked: null,
                }
                setMessages(ms => [...ms, msg])
                setStats(s => ({ count: s.count + 1, totalSec: s.totalSec + (Number(d.seconds) || 0) }))
                result = msg

                setRevealing(true)
                let n = 0
                clearInterval(revealTimer.current)
                revealTimer.current = setInterval(() => {
                    n += 4
                    setMessages(ms => ms.map(m => (m.id === msg.id ? { ...m, shown: n } : m)))
                    if (n >= total) {
                        clearInterval(revealTimer.current)
                        setRevealing(false)
                    }
                }, 30)
            }
        } catch {
            if (ep === epoch.current) fail('Could not reach the server. Make sure uvicorn is running.')
        } finally {
            busyRef.current = false
            setBusy(false)
        }
        return result
    }, [mode])

    const rate = useCallback((id, v) => {
        setMessages(ms => ms.map(m => (m.id === id ? { ...m, liked: m.liked === v ? null : v } : m)))
    }, [])

    const clear = useCallback(() => {
        epoch.current += 1
        convId.current = null
        clearInterval(revealTimer.current)
        clearTimeout(flashTimer.current)
        setMessages([])
        setRevealing(false)
        setErrorFlash(false)
    }, [])

    // History se purani conversation kholna. Jawab ke intezar mein ho to false.
    const open = useCallback(conv => {
        if (busyRef.current) return false
        clearInterval(revealTimer.current)
        clearTimeout(flashTimer.current)
        const msgs = conv.messages.map((m, i) => {
            const base = { ...m, id: i + 1 }
            if (m.role !== 'bot') return base
            const total = toUnits(m.text).length
            return { ...base, total, shown: total }
        })
        nextId.current = msgs.length + 1
        convId.current = conv.id
        skipSave.current = true
        setMessages(msgs)
        setRevealing(false)
        setErrorFlash(false)
        return true
    }, [])

    const currentId = useCallback(() => convId.current, [])

    return { messages, busy, revealing, errorFlash, stats, send, rate, clear, open, currentId }
}