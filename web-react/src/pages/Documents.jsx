import { useEffect, useMemo, useState } from 'react'
import './Pages.css'

const TYPES = ['ALL', 'POLICY', 'INFO']

export default function Documents() {
    const [docs, setDocs] = useState(null)
    const [error, setError] = useState(false)
    const [q, setQ] = useState('')
    const [type, setType] = useState('ALL')
    const [tick, setTick] = useState(0)

    useEffect(() => {
        let alive = true
        setDocs(null)
        setError(false)
        fetch('/documents')
            .then(r => { if (!r.ok) throw new Error('bad'); return r.json() })
            .then(d => alive && setDocs(Array.isArray(d) ? d : []))
            .catch(() => alive && setError(true))
        return () => { alive = false }
    }, [tick])

    const list = useMemo(() => {
        if (!docs) return []
        const s = q.trim().toLowerCase()
        return docs.filter(d =>
            (type === 'ALL' || d.type === type) &&
            (!s || d.title.toLowerCase().includes(s) || d.doc_name.toLowerCase().includes(s)))
    }, [docs, q, type])

    const totalChunks = docs ? docs.reduce((a, d) => a + d.chunks, 0) : 0

    return (
        <div className="page">
            <div className="page-head">
                <div>
                    <small>DOCUMENTS</small>
                    <h2>Knowledge sources</h2>
                    {docs && <p className="muted">{docs.length} documents, {totalChunks.toLocaleString()} searchable chunks</p>}
                </div>
                <input
                    className="search"
                    value={q}
                    onChange={e => setQ(e.target.value)}
                    placeholder="Search documents..."
                    aria-label="Search documents"
                />
            </div>

            <div className="seg doc-filter" role="group" aria-label="Filter by type">
                {TYPES.map(t => (
                    <button key={t} className={type === t ? 'on' : ''} onClick={() => setType(t)}>{t}</button>
                ))}
            </div>

            {error && (
                <div className="empty-box">
                    Could not load documents. Make sure the backend is running.
                    <div><button className="ghost" onClick={() => setTick(n => n + 1)}>RETRY</button></div>
                </div>
            )}

            {!error && docs === null && (
                <div className="doc-grid">
                    {[0, 1, 2].map(i => <div className="doc-card doc-skel" key={i}><i /><i /><i /></div>)}
                </div>
            )}

            {!error && docs !== null && list.length === 0 && (
                <div className="empty-box">
                    {docs.length === 0 ? 'No documents are indexed yet.' : 'No document matches your search or filter.'}
                </div>
            )}

            {!error && list.length > 0 && (
                <div className="doc-grid">
                    {list.map(d => (
                        <article className="doc-card" key={d.doc_name}>
                            <div className="doc-top">
                                <span className={`badge ${d.type.toLowerCase()}`}>{d.type}</span>
                            </div>
                            <h3>{d.title}</h3>
                            <div className="doc-stats">
                                <div><b>{d.pages ?? 'N/A'}</b><span>pages</span></div>
                                <div><b>{d.chunks}</b><span>chunks</span></div>
                            </div>
                            <button className="ghost" disabled title="Available once the backend can serve the PDF files">
                                OPEN DOCUMENT
                            </button>
                        </article>
                    ))}
                </div>
            )}
        </div>
    )
}
