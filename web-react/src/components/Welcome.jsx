const DOCS_CARDS = [
    { icon: '§', title: 'Academic Policies', q: 'How is GPA calculated?' },
    { icon: '✓', title: 'Attendance & Examinations', q: 'What is the attendance policy?' },
    { icon: '▤', title: 'University Documents', q: 'Which documents are required for admission?' },
    { icon: '◷', title: 'Academic Calendar', q: 'When do semester exams take place?' },
    { icon: 'ⓘ', title: 'General University Information', q: 'What programs does Bahria University offer?' },
    { icon: '✦', title: 'Ask Anything', q: 'late fee kitni hai?' },
]

const GENERAL_CARDS = [
    { icon: '◈', title: 'AI basics', q: 'What is the difference between AI and ML?' },
    { icon: '⌘', title: 'Programming', q: 'Python mein list aur tuple mein kya farq hai?' },
    { icon: '✦', title: 'Concepts', q: 'Explain what RAG means' },
    { icon: '✎', title: 'Study help', q: 'Mujhe study plan banane mein madad karo' },
]

export default function Welcome({ mode, onPick }) {
    const general = mode === 'general'
    const cards = general ? GENERAL_CARDS : DOCS_CARDS
    return (
        <div className="welcome">
            <h2>{general ? 'Ask me anything' : 'What would you like to know?'}</h2>
            <p>
                {general
                    ? "General mode answers from the AI's general knowledge. It is not verified against Bahria's official documents."
                    : "Ask about Bahria's official documents in English, Roman Urdu or Urdu. Answers include citations."}
            </p>
            <div className="wcards">
                {cards.map(c => (
                    <button key={c.title} className="wcard" onClick={() => onPick(c.q)}>
                        <span className="wcard-icon">{c.icon}</span>
                        <b>{c.title}</b>
                        <small>{c.q}</small>
                    </button>
                ))}
            </div>
        </div>
    )
}