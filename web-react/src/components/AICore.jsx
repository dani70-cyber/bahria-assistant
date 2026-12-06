import { useEffect, useRef } from 'react'
import './AICore.css'

const TAU = Math.PI * 2

// Har state ka apna "shakhsiyat" parameter set. Frame by frame in ke beech smooth lerp hota hai.
const T = {
    idle: { col: [0, 229, 255], glow: 0.45, spin: 0.15, scan: 0, inward: 0, outward: 0, chase: 0, jitter: 0, alive: 1, dust: 0.55, wave: 0, ripple: 0 },
    listening: { col: [40, 255, 205], glow: 0.7, spin: 0.05, scan: 0, inward: 1, outward: 0, chase: 0, jitter: 0, alive: 1, dust: 1, wave: 0, ripple: 1 },
    processing: { col: [110, 140, 255], glow: 0.7, spin: 2.2, scan: 1, inward: 0, outward: 0, chase: 0, jitter: 0, alive: 1, dust: 0.8, wave: 0, ripple: 0 },
    responding: { col: [150, 245, 255], glow: 0.95, spin: 0.5, scan: 0, inward: 0, outward: 1, chase: 1, jitter: 0, alive: 1, dust: 1, wave: 0, ripple: 0 },
    speaking: { col: [60, 200, 255], glow: 0.8, spin: 0.3, scan: 0, inward: 0, outward: 0, chase: 0, jitter: 0, alive: 1, dust: 0.6, wave: 1, ripple: 0 },
    error: { col: [255, 77, 109], glow: 0.8, spin: 0, scan: 0, inward: 0, outward: 0, chase: 0, jitter: 1, alive: 1, dust: 0.7, wave: 0, ripple: 0 },
    disconnected: { col: [110, 125, 145], glow: 0.08, spin: 0, scan: 0, inward: 0, outward: 0, chase: 0, jitter: 0, alive: 0.35, dust: 0, wave: 0, ripple: 0 },
}

const RINGS = [
    { r: 1.9, n: 3, w: 3, dir: 1, s: 0.9, fill: 0.6 },
    { r: 2.6, n: 6, w: 2.2, dir: -1, s: 0.6, fill: 0.55 },
    { r: 3.3, n: 10, w: 1.6, dir: 1, s: 0.4, fill: 0.5 },
    { r: 3.9, n: 36, w: 1.2, dir: -1, s: 0.15, fill: 0.5 },
]

const LABELS = {
    idle: 'READY TO ASSIST',
    listening: 'LISTENING',
    processing: 'SEARCHING DOCUMENTS',
    responding: 'RESPONDING',
    speaking: 'SPEAKING',
    error: 'ERROR',
    disconnected: 'DISCONNECTED',
}

const SUBS = {
    idle: 'Standing by for your question',
    listening: 'Microphone is active',
    processing: 'Retrieving and reasoning',
    responding: 'Delivering the answer',
    speaking: 'Reading the answer aloud',
    error: 'Something went wrong',
    disconnected: 'Backend unreachable',
}

export default function AICore({ state, pulse = 0, mode = 'docs', preview = false, size = 280 }) {
    const canvasRef = useRef(null)
    const stateRef = useRef(state)
    const envRef = useRef(0)       // speech word-pulse ka asar (asli onboundary events se)
    const spawnRef = useRef(0)
    const firstPulse = useRef(true)
    const redrawRef = useRef(null) // sirf reduced-motion mein use hota hai

    useEffect(() => {
        stateRef.current = state
        if (redrawRef.current) redrawRef.current()
    }, [state])

    useEffect(() => {
        if (firstPulse.current) { firstPulse.current = false; return }
        envRef.current = 1
        spawnRef.current += 1
    }, [pulse])

    useEffect(() => {
        const cv = canvasRef.current
        const ctx = cv.getContext('2d')
        const dpr = Math.min(window.devicePixelRatio || 1, 2)
        cv.width = size * dpr
        cv.height = size * dpr
        ctx.scale(dpr, dpr)

        const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
        const cx = size / 2
        const cy = size / 2
        const R0 = size * 0.115

        const first = T[stateRef.current] || T.idle
        const cur = { ...first, col: [...first.col] }
        const ang = RINGS.map(() => Math.random() * TAU)
        const parts = Array.from({ length: 56 }, () => {
            const r0 = R0 * (1.5 + Math.random() * 2.6)
            return { a: Math.random() * TAU, r0, r: r0, k: Math.random(), dir: Math.random() < 0.5 ? -1 : 1, sz: 0.8 + Math.random() * 1.6 }
        })
        const ripples = []
        let spawnT = 0
        let spawnSeen = 0
        let scanA = 0
        let t = 0
        let last = performance.now()

        function frame(now) {
            const dt = reduce ? 0.016 : Math.min(0.05, (now - last) / 1000)
            last = now
            t += dt
            const st = stateRef.current
            const tg = T[st] || T.idle
            const k = reduce ? 1 : Math.min(1, dt * 4)
            for (const key in tg) if (key !== 'col') cur[key] += (tg[key] - cur[key]) * k
            for (let i = 0; i < 3; i++) cur.col[i] += (tg.col[i] - cur.col[i]) * k

            const [cr, cg, cb] = cur.col.map(Math.round)
            const rgba = a => `rgba(${cr},${cg},${cb},${Math.max(0, Math.min(1, a))})`

            envRef.current *= Math.exp(-dt * 4.5)
            const env = envRef.current
            const err = cur.jitter

            let flick = 1
            if (st === 'disconnected') flick = Math.sin(t * 23) * Math.sin(t * 7.3) > 0.75 ? 0.35 : 1
            if (st === 'error') flick = 0.6 + 0.4 * Math.abs(Math.sin(t * 8))

            ctx.clearRect(0, 0, size, size)

            // 1) Core ki glow
            const breath = 1 + 0.05 * Math.sin(t * (1.1 + cur.spin * 0.3)) + 0.22 * env * cur.wave
            const coreR = R0 * breath
            const gR = R0 * (2.4 + cur.glow * 1.6)
            const g = ctx.createRadialGradient(cx, cy, coreR * 0.2, cx, cy, gR)
            g.addColorStop(0, rgba(cur.glow * 0.55 * flick))
            g.addColorStop(1, rgba(0))
            ctx.fillStyle = g
            ctx.beginPath(); ctx.arc(cx, cy, gR, 0, TAU); ctx.fill()

            // 2) Tick ring (bahar ki scale)
            ctx.strokeStyle = rgba(0.18 * flick)
            ctx.lineWidth = 1
            ctx.beginPath()
            for (let j = 0; j < 60; j++) {
                const a = (j / 60) * TAU + ang[3] * 0.2
                const r1 = size * 0.462
                const r2 = size * (j % 5 === 0 ? 0.488 : 0.475)
                ctx.moveTo(cx + Math.cos(a) * r1, cy + Math.sin(a) * r1)
                ctx.lineTo(cx + Math.cos(a) * r2, cy + Math.sin(a) * r2)
            }
            ctx.stroke()

            // 3) Disconnected: toota hua dotted outline
            if (cur.alive < 0.9) {
                ctx.setLineDash([2, 9])
                ctx.strokeStyle = rgba((1 - cur.alive) * 0.5 * flick)
                ctx.lineWidth = 1
                ctx.beginPath(); ctx.arc(cx, cy, R0 * 3.9, 0, TAU); ctx.stroke()
                ctx.setLineDash([])
            }

            // 4) Scan beam (processing)
            if (cur.scan > 0.02) {
                scanA += dt * 3.4
                const rr = R0 * 3.9
                if (ctx.createConicGradient) {
                    const f = 1.1 / TAU
                    const cgd = ctx.createConicGradient(scanA - 1.1, cx, cy)
                    cgd.addColorStop(0, rgba(0))
                    cgd.addColorStop(f, rgba(0.4 * cur.scan))
                    cgd.addColorStop(Math.min(0.999, f + 0.001), rgba(0))
                    cgd.addColorStop(1, rgba(0))
                    ctx.fillStyle = cgd
                    ctx.beginPath(); ctx.moveTo(cx, cy); ctx.arc(cx, cy, rr, 0, TAU); ctx.fill()
                }
                ctx.strokeStyle = rgba(0.9 * cur.scan)
                ctx.lineWidth = 1.5
                ctx.beginPath()
                ctx.moveTo(cx + Math.cos(scanA) * coreR * 1.2, cy + Math.sin(scanA) * coreR * 1.2)
                ctx.lineTo(cx + Math.cos(scanA) * rr, cy + Math.sin(scanA) * rr)
                ctx.stroke()
            }

            // 5) Segmented rings
            RINGS.forEach((rg, i) => {
                ang[i] += rg.dir * rg.s * cur.spin * dt
                const n = rg.n
                const step = TAU / n
                const span = step * rg.fill
                ctx.lineWidth = rg.w
                ctx.lineCap = 'round'
                for (let j = 0; j < n; j++) {
                    if (((j * 7) % n) / n >= cur.alive) continue
                    let a0 = ang[i] + j * step
                    let rr = rg.r * R0
                    if (err > 0.01) { a0 += (Math.random() - 0.5) * 0.35 * err; rr += (Math.random() - 0.5) * 7 * err }
                    let al = 0.5 - i * 0.07
                    if (cur.chase > 0.01) {
                        const ph = (((j / n) - t * 0.9 * (1 + i * 0.2) * rg.dir) % 1 + 1) % 1
                        al += cur.chase * Math.max(0, 1 - ph * 4) * 0.5
                    }
                    ctx.strokeStyle = rgba(al * (0.5 + cur.glow * 0.6) * flick)
                    ctx.beginPath(); ctx.arc(cx, cy, rr, a0, a0 + span); ctx.stroke()
                }
            })

            // 6) Ripples: listening mein andar ki taraf, speaking mein har lafz par bahar ki taraf
            if (cur.ripple > 0.3) {
                spawnT -= dt
                if (spawnT <= 0) { ripples.push({ r: R0 * 4.0, v: -62 }); spawnT = 0.75 }
            }
            while (spawnSeen < spawnRef.current) {
                spawnSeen++
                if (st === 'speaking') ripples.push({ r: R0 * 1.4, v: 95 })
        else if (st === 'listening') ripples.push({ r: R0 * 4.0, v: -62 })
            }
            const lo = R0 * 1.3
            const hi = R0 * 4.0
            for (let i = ripples.length - 1; i >= 0; i--) {
                const rp = ripples[i]
                rp.r += rp.v * dt
                if (rp.r < lo || rp.r > hi) { ripples.splice(i, 1); continue }
                const prog = (rp.r - lo) / (hi - lo)
                const al = rp.v < 0 ? prog : 1 - prog
                ctx.strokeStyle = rgba(0.6 * al * flick)
                ctx.lineWidth = 1.4
                ctx.beginPath(); ctx.arc(cx, cy, rp.r, 0, TAU); ctx.stroke()
            }

            // 7) Speaking waveform ring
            if (cur.wave > 0.02) {
                const base = R0 * 2.25
                const amp = cur.wave * (2.2 + 11 * env)
                ctx.strokeStyle = rgba(0.9 * cur.wave * flick)
                ctx.lineWidth = 2
                ctx.beginPath()
                for (let j = 0; j <= 120; j++) {
                    const a = (j / 120) * TAU
                    const r = base + amp * (Math.sin(a * 7 + t * 6) * 0.6 + Math.sin(a * 13 - t * 9) * 0.4)
                    const x = cx + Math.cos(a) * r
                    const y = cy + Math.sin(a) * r
                    if (j) ctx.lineTo(x, y); else ctx.moveTo(x, y)
                }
                ctx.closePath(); ctx.stroke()
            }

            // 8) Particles
            if (cur.dust > 0.02) {
                const streak = cur.inward + cur.outward
                parts.forEach(p => {
                    p.a += p.dir * (0.1 + 0.25 * p.k) * (0.5 + Math.abs(cur.spin) * 0.5) * dt
                    if (cur.inward > 0.3) {
                        p.r -= cur.inward * (38 + p.k * 45) * dt
                        if (p.r < R0 * 1.35) { p.r = R0 * (3.9 + Math.random() * 0.4); p.a = Math.random() * TAU }
                    } else if (cur.outward > 0.3) {
                        p.r += cur.outward * (48 + p.k * 60) * dt
                        if (p.r > R0 * 4.1) { p.r = R0 * 1.35; p.a = Math.random() * TAU }
                    } else {
                        p.r += (p.r0 - p.r) * Math.min(1, dt * 1.2)
                    }
                    if (err > 0.01) { p.a += (Math.random() - 0.5) * 0.25 * err; p.r += (Math.random() - 0.5) * 5 * err }

                    const x = cx + Math.cos(p.a) * p.r
                    const y = cy + Math.sin(p.a) * p.r
                    ctx.fillStyle = rgba((0.35 + 0.5 * p.k) * cur.dust * flick)
                    if (streak > 0.3) {
                        const len = 5 + 6 * p.k
                        const d = cur.inward > cur.outward ? 1 : -1
                        ctx.strokeStyle = ctx.fillStyle
                        ctx.lineWidth = p.sz * 0.9
                        ctx.beginPath()
                        ctx.moveTo(x, y)
                        ctx.lineTo(cx + Math.cos(p.a) * (p.r + d * len), cy + Math.sin(p.a) * (p.r + d * len))
                        ctx.stroke()
                    } else {
                        ctx.beginPath(); ctx.arc(x, y, p.sz, 0, TAU); ctx.fill()
                    }
                })
            }

            // 9) Core disc + nishaan
            const cg2 = ctx.createRadialGradient(cx, cy, 0, cx, cy, coreR)
            cg2.addColorStop(0, rgba(0.35 * flick))
            cg2.addColorStop(1, rgba(0.08))
            ctx.fillStyle = cg2
            ctx.shadowColor = rgba(0.9)
            ctx.shadowBlur = 14 * cur.glow
            ctx.beginPath(); ctx.arc(cx, cy, coreR, 0, TAU); ctx.fill()
            ctx.strokeStyle = rgba(0.9 * flick)
            ctx.lineWidth = 1.6
            ctx.stroke()
            ctx.shadowBlur = 0

            ctx.fillStyle = rgba(0.95 * flick)
            ctx.font = `700 ${Math.round(size * 0.07)}px "Segoe UI", system-ui, sans-serif`
            ctx.textAlign = 'center'
            ctx.textBaseline = 'middle'
            ctx.fillText(st === 'error' ? '!' : st === 'disconnected' ? '\u00d7' : 'BU', cx, cy + 1)
        }

        let raf = 0
        if (reduce) {
            redrawRef.current = () => frame(performance.now())
            redrawRef.current()
        } else {
            const loop = now => { frame(now); raf = requestAnimationFrame(loop) }
            raf = requestAnimationFrame(loop)
        }
        return () => { cancelAnimationFrame(raf); redrawRef.current = null }
    }, [size])

    const label = state === 'processing' && mode === 'general' ? 'THINKING' : LABELS[state]

    return (
        <div className="aicore" data-state={state}>
            <canvas ref={canvasRef} className="aicore-canvas" aria-hidden="true" />
            <div className="aicore-label" role="status" aria-live="polite">
                {label}{preview ? ' \u00b7 PREVIEW' : ''}
            </div>
            <div className="aicore-sub">{SUBS[state]}</div>
        </div>
    )
}