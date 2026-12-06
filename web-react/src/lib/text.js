export const DOCS = {
    handbook_spring_2026: 'Student Handbook',
    admission_policy: 'Admission Policy',
    anti_plagiarism_2023: 'Anti-Plagiarism',
    drug_handbook_2026: 'Drug Policy',
    prospectus_2026: 'Prospectus 2026',
}

export const isUrdu = s => /[\u0600-\u06FF]/.test(s)

const SPLIT = /(\[[a-z0-9_]+,\s*p\d+\]|\*\*[^*]+\*\*)/gi

// Text ko chhote "units" mein todta hai. Citation aur bold aik unit hain,
// taake typing reveal beech mein "[handbook_" jaisa kachra na dikhaye.
export function toUnits(text) {
    const units = []
    String(text || '').split(SPLIT).forEach(p => {
        if (!p) return
        const m = p.match(/^\[([a-z0-9_]+),\s*p(\d+)\]$/i)
        if (m) units.push({ type: 'cite', doc: m[1], page: m[2] })
        else if (p.startsWith('**') && p.endsWith('**') && p.length > 4)
            units.push({ type: 'bold', text: p.slice(2, -2) })
        else p.split(/(\s+)/).forEach(w => w && units.push({ type: 'text', text: w }))
    })
    return units
}