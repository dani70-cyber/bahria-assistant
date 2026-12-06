import { useCallback, useEffect, useRef, useState } from 'react'

const SR = typeof window !== 'undefined' ? window.SpeechRecognition || window.webkitSpeechRecognition : null
const CODES = { EN: 'en-US', UR: 'ur-PK' }
const ERRORS = {
    'not-allowed': 'Microphone permission is blocked. Allow it from the lock icon in the address bar, then try again.',
    'service-not-allowed': 'Microphone permission is blocked. Allow it from the lock icon in the address bar, then try again.',
    'no-speech': 'No speech detected. Tap the mic and try again.',
    'audio-capture': 'No microphone was found on this device.',
    network: 'Speech recognition needs an internet connection.',
    aborted: '',
}

export function useVoice() {
    const [listening, setListening] = useState(false)
    const [interim, setInterim] = useState('')
    const [error, setError] = useState('')
    const [micPulse, setMicPulse] = useState(0) // asli mic level ke peaks par +1
    const [lang, setLang] = useState(() => {
        try { return localStorage.getItem('buai_vlang') === 'UR' ? 'UR' : 'EN' } catch { return 'EN' }
    })

    const recRef = useRef(null)
    const meterRef = useRef(null)
    const finalRef = useRef('')
    const cbRef = useRef(null)
    const langRef = useRef(lang)
    useEffect(() => { langRef.current = lang }, [lang])

    // Error 6 second baad khud hat jaye
    useEffect(() => {
        if (!error) return
        const t = setTimeout(() => setError(''), 6000)
        return () => clearTimeout(t)
    }, [error])

    const stopMeter = useCallback(() => {
        const m = meterRef.current
        if (!m) return
        clearInterval(m.timer)
        m.stream.getTracks().forEach(t => t.stop())
        m.ctx.close().catch(() => { })
        meterRef.current = null
    }, [])

    // Mic ki asli awaaz naapna (sirf visual ke liye; na chale to recognition phir bhi chalta hai)
    const startMeter = useCallback(async () => {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
            const Ctx = window.AudioContext || window.webkitAudioContext
            const ctx = new Ctx()
            if (!recRef.current) { // is dauran sunna band ho chuka
                stream.getTracks().forEach(t => t.stop())
                ctx.close().catch(() => { })
                return
            }
            const an = ctx.createAnalyser()
            an.fftSize = 512
            ctx.createMediaStreamSource(stream).connect(an)
            const buf = new Uint8Array(an.fftSize)
            let lastT = 0
            const timer = setInterval(() => {
                an.getByteTimeDomainData(buf)
                let s = 0
                for (let i = 0; i < buf.length; i++) { const x = (buf[i] - 128) / 128; s += x * x }
                const rms = Math.sqrt(s / buf.length)
                const now = performance.now()
                if (rms > 0.05 && now - lastT > 220) { lastT = now; setMicPulse(p => p + 1) }
            }, 60)
            meterRef.current = { stream, ctx, timer }
        } catch { /* optional */ }
    }, [])

    const start = useCallback(onFinal => {
        if (!SR) { setError('Voice input is not supported in this browser. Use Chrome or Edge.'); return }
        if (recRef.current) return
        setError('')
        cbRef.current = onFinal
        finalRef.current = ''

        const rec = new SR()
        rec.lang = CODES[langRef.current]
        rec.interimResults = true
        rec.continuous = false

        rec.onstart = () => { setListening(true); startMeter() }
        rec.onresult = e => {
            let fin = '', tmp = ''
            for (let i = 0; i < e.results.length; i++) {
                const r = e.results[i]
                if (r.isFinal) fin += r[0].transcript
                else tmp += r[0].transcript
            }
            if (fin) finalRef.current = fin
            setInterim(fin || tmp)
        }
        rec.onerror = e => {
            const msg = ERRORS[e.error]
            if (msg !== '') setError(msg || 'Voice recognition failed. Please try typing instead.')
        }
        rec.onend = () => {
            recRef.current = null
            setListening(false)
            setInterim('')
            stopMeter()
            const text = finalRef.current.trim()
            finalRef.current = ''
            if (text) cbRef.current?.(text, langRef.current)
        }

        recRef.current = rec
        try { rec.start() } catch { recRef.current = null; setError('Voice input is already active.') }
    }, [startMeter, stopMeter])

    const stop = useCallback(() => { recRef.current?.stop() }, [])

    const toggleLang = useCallback(() => {
        const n = langRef.current === 'EN' ? 'UR' : 'EN'
        setLang(n)
        try { localStorage.setItem('buai_vlang', n) } catch { /* ignore */ }
    }, [])

    useEffect(() => () => { recRef.current?.abort(); stopMeter() }, [stopMeter])

    return { supported: !!SR, listening, interim, error, lang, toggleLang, micPulse, start, stop }
}