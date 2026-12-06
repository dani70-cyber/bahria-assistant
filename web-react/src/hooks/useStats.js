import { useEffect, useState } from 'react'

// /stats sirf tab laata hai jab /health ka jawab aa chuka ho. Backend offline ho to error.
export function useStats(online) {
    const [state, setState] = useState({ data: null, loading: true, error: false })

    useEffect(() => {
        if (online === null) return
        if (online === false) {
            setState(s => ({ ...s, loading: false, error: true }))
            return
        }
        let alive = true
        setState(s => ({ ...s, loading: true, error: false }))
        fetch('/stats')
            .then(r => { if (!r.ok) throw new Error('bad'); return r.json() })
            .then(d => alive && setState({ data: d, loading: false, error: false }))
            .catch(() => alive && setState(s => ({ ...s, loading: false, error: true })))
        return () => { alive = false }
    }, [online])

    return state
}
