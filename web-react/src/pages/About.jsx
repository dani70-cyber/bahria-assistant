import './Pages.css'

const STEPS = [
    ['Language detection', 'English, Roman Urdu or Urdu is detected so BUAi answers in the same language.'],
    ['Knowledge Graph', 'Hand-curated facts (fees, grading, penalties) matched by keywords.'],
    ['Document retrieval (RAG)', 'bge-m3 embeddings + ChromaDB find the most relevant passages in the official documents.'],
    ['One LLM call', 'Facts and passages go into a single prompt (Gemini, with Groq as backup).'],
    ['Answer with citations', 'Every answer points to the document and page it came from.'],
]

export default function About() {
    return (
        <div className="page">
            <div className="page-head">
                <div>
                    <small>ABOUT</small>
                    <h2>BUAi · Bahria Smart Assistant</h2>
                </div>
            </div>

            <div className="info-grid">
                <section className="info-card wide">
                    <small>WHAT IT IS</small>
                    <p>
                        BUAi answers questions about Bahria University's official documents (Student Handbook, Admission Policy,
                        Anti-Plagiarism Policy, Drug Policy Handbook and Prospectus) in English, Roman Urdu and Urdu, with a document
                        and page citation. Built as a Semester Project for the Bahria University AI course.
                    </p>
                </section>

                <section className="info-card">
                    <small>MODES</small>
                    <p><b>Official docs:</b> answers only from the official documents, and says so when the answer is not in them.</p>
                    <p><b>General chat:</b> answers from general AI knowledge, clearly marked as not verified.</p>
                </section>

                <section className="info-card">
                    <small>VOICE</small>
                    <p>Speak your question in English or Urdu, and have answers read aloud. Uses your browser's speech features (Chrome or Edge recommended).</p>
                </section>

                <section className="info-card wide">
                    <small>HOW IT WORKS</small>
                    <ol className="steps">
                        {STEPS.map(([t, d]) => (
                            <li key={t}><b>{t}</b><span>{d}</span></li>
                        ))}
                    </ol>
                </section>

                <section className="info-card wide">
                    <small>GOOD TO KNOW</small>
                    <p>
                        Each question is answered on its own, so BUAi does not remember your previous message. Write complete
                        questions. For anything important, confirm with the university office.
                    </p>
                </section>
            </div>
        </div>
    )
}