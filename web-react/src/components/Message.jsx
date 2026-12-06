import { useMemo, useState } from 'react'
import { DOCS, isUrdu, toUnits } from '../lib/text'

function Units({ units, count }) {
    return units.slice(0, count).map((u, i) => {
        if (u.type === 'cite') {
            const name = DOCS[u.doc] || u.doc
            return <span key={i} className="cite" title={`${name}, page ${u.page}`}>{name} · p.{u.page}</span>
        }
        if (u.type === 'bold') return <b key={i}>{u.text}</b>
        return u.text
    })
}

export default function Message({
    m, canRegen, speaking, speechOk, onSpeak, onStop, onRegen, onRate, onRetry,
}) {
    const [copied, setCopied] = useState(null)
    const isBot = m.role === 'bot'
    const units = useMemo(
        () => (isBot && !m.err ? toUnits(m.text) : []),
        [isBot, m.err, m.text],
    )
    const done = !isBot || m.err || m.shown >= m.total

    const copy = async () => {
        try {
            await navigator.clipboard.writeText(m.text.replace(/\*\*/g, ''))
            setCopied('ok')
        } catch {
            setCopied('fail')
        }
        setTimeout(() => setCopied(null), 1500)
    }

    return (
        <div className={`msg ${m.role}${m.err ? ' err' : ''}`}>
            <div className={`bubble${isUrdu(m.text) ? ' rtl' : ''}`}>
                {isBot && !m.err ? <Units units={units} count={m.shown} /> : m.text}
            </div>

            {isBot && !m.err && done && (
                <div className="acts">
                    <button className="act" onClick={copy} title="Copy response" aria-label="Copy response">
                        {copied === 'ok' ? '✓ Copied' : copied === 'fail' ? 'Copy failed' : '⧉'}
                    </button>
                    {canRegen && (
                        <button className="act" onClick={() => onRegen(m)} title="Regenerate response" aria-label="Regenerate response">↻</button>
                    )}
                    <button className={`act ${m.liked === 'up' ? 'on' : ''}`} onClick={() => onRate(m.id, 'up')}
                        title="Like (saved on this page only)" aria-label="Like" aria-pressed={m.liked === 'up'}>👍</button>
                    <button className={`act ${m.liked === 'down' ? 'on' : ''}`} onClick={() => onRate(m.id, 'down')}
                        title="Dislike (saved on this page only)" aria-label="Dislike" aria-pressed={m.liked === 'down'}>👎</button>
                    {speechOk && (speaking
                        ? <button className="act on" onClick={onStop} title="Stop speaking" aria-label="Stop speaking">■</button>
                        : <button className="act" onClick={() => onSpeak(m)} title="Read aloud" aria-label="Read aloud">🔊</button>)}
                    {m.mode === 'general' && <span className="tag">GENERAL ANSWER · NOT VERIFIED</span>}
                </div>
            )}

            {m.err && (
                <div className="acts">
                    <button className="act" onClick={() => onRetry(m)}>↻ Retry</button>
                </div>
            )}
        </div>
    )
}