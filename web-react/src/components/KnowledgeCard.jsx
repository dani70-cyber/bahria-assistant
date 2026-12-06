import CountUp from './CountUp'

function fmtDate(iso) {
    if (!iso) return null
    const d = new Date(iso)
    if (isNaN(d)) return null
    return d.toLocaleString([], { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}

export default function KnowledgeCard({ kb }) {
    const { data, loading, error } = kb
    const last = data ? fmtDate(data.last_indexed) : null
    const ready = data && data.indexing_status === 'ready'

    return (
        <div className="side-card">
            <small>KNOWLEDGE BASE</small>

            {loading && !data && (
                <div className="kb-skel" aria-label="Loading knowledge base">
                    <i /><i /><i /><i />
                </div>
            )}

            {error && !data && (
                <p className="muted">Unavailable. Could not load the knowledge base stats from the backend.</p>
            )}

            {data && (
                <>
                    <div className="row"><span>Documents</span><b><CountUp value={data.documents} /></b></div>
                    <div className="row"><span>Chunks</span><b><CountUp value={data.chunks} /></b></div>
                    <div className="row"><span>KG facts</span><b><CountUp value={data.kg_facts} /></b></div>
                    <div className="row"><span>KG topics</span><b><CountUp value={data.kg_subjects} /></b></div>
                    <div className="row"><span>Languages</span><b>{data.languages.length}</b></div>
                    <div className="row">
                        <span>Index</span>
                        <b className={ready ? 'kb-ok' : 'kb-bad'}>{ready ? 'Ready' : 'Unavailable'}</b>
                    </div>
                    <div className="row"><span>Last indexed</span><b>{last || 'Unavailable'}</b></div>
                </>
            )}
        </div>
    )
}
