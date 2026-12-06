import { useEffect, useRef, useState } from 'react'

// Number ko pichli value se nayi value tak smooth chalata hai
export default function CountUp({ value, ms = 900 }) {
    const [n, setN] = useState(0)
    const from = useRef(0)

    useEffect(() => {
        const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
        if (reduce) { setN(value); from.current = value; return }
        const start = performance.now()
        const a = from.current
        let raf = 0
        const tick = now => {
            const p = Math.min(1, (now - start) / ms)
            const e = 1 - Math.pow(1 - p, 3)
            const v = Math.round(a + (value - a) * e)
            setN(v)
            from.current = v
            if (p < 1) raf = requestAnimationFrame(tick)
        }
        raf = requestAnimationFrame(tick)
        return () => cancelAnimationFrame(raf)
    }, [value, ms])

    return <>{n.toLocaleString()}</>
}
