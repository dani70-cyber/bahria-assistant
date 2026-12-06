import { useMemo, useState } from 'react'
import { loadAll, removeConv } from '../lib/history'
import './Pages.css'

export default function History({ onOpen, onDelete }) {
    const [convs, setConvs] = useState(() => loadAll())
    const [q, setQ] = useState('')
    const [confirmId, setConfirmId] = useState(null)
    const [note, setNote] = useState('')

    const list = useMemo(() => {
        const s = q.trim().toLowerCase()
        if (!s) return convs
        return convs.filter(c => c.title.toLowerCase().includes(s) || c.messages.some(m => m.text.toLowerCase().includes(s)))
    }, [convs, q])

    const open = c => setNote(onOpen(c) ? '' : 'Please wait for the current answer to finish.')
    const del = id => {
        removeConv(id)
        onDelete(id)
        setConvs(loadAll())
        setConfirmId(null)
    }

    return (
        <div className="page">
            <div className="page-head">
                <div>
                    <small>HISTORY</small>
                    <h2>Past conversations</h2>
                </div>
                <input
                    className="search"
                    value={q}
                    onChange={e => setQ(e.target.value)}
                    placeholder="Search conversations..."
                    aria-label="Search conversations"
                />
            </div>

            {note && <div className="voice-note" role="alert">{note}</div>}

            {list.length === 0 ? (
                <div className="empty-box">
                    {convs.length === 0
                        ? 'No saved conversations yet. Ask something in Assistant and it will appear here. (Saved in this browser only.)'
                        : 'No conversation matches your search.'}
                </div>
            ) : (
                <div className="hist-list">
                    {list.map(c => {
                        const n = c.messages.filter(m => m.role === 'user').length
                        return (
                            <div className="hist-item" key={c.id}>
                                <button className="hist-open" onClick={() => open(c)}>
                                    <b>{c.title}</b>
                                    <span>
                                        {new Date(c.t).toLocaleString([], { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })}
                                        {' · '}{n} question{n === 1 ? '' : 's'}
                                    </span>
                                </button>
                                {confirmId === c.id ? (
                                    <span className="confirm">
                                        Delete?
                                        <button className="act on" onClick={() => del(c.id)}>Yes</button>
                                        <button className="act" onClick={() => setConfirmId(null)}>Cancel</button>
                                    </span>
                                ) : (
                                    <button className="act" onClick={() => setConfirmId(c.id)} aria-label="Delete conversation" title="Delete conversation">🗑</button>
                                )}
                            </div>
                        )
                    })}
                </div>
            )}
        </div>
    )
}