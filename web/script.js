const $ = (id) => document.getElementById(id);
const DOCS = {
    handbook_spring_2026: 'Student Handbook',
    admission_policy: 'Admission Policy',
    anti_plagiarism_2023: 'Anti-Plagiarism',
    drug_handbook_2026: 'Drug Policy',
    prospectus_2026: 'Prospectus 2026'
};
const MODES = {
    docs: {
        title: 'Official documents assistant',
        placeholder: 'Type or speak your question...',
        heading: 'What would you like to know?',
        text: "Ask about Bahria's official documents in English, Roman Urdu or Urdu. Answers include citations.",
        examples: [['What is the attendance policy?', 'English'], ['late fee kitni hai?', 'Roman Urdu'],
        ['plagiarism ki saza kya hai?', 'Roman Urdu'], ['اٹینڈنس کی شرط کیا ہے؟', 'Urdu']]
    },
    general: {
        title: 'General assistant',
        placeholder: 'Ask me anything (general knowledge)...',
        heading: 'Ask me anything',
        text: "General mode answers from the AI's general knowledge. It is not verified against Bahria's official documents.",
        examples: [['What is the difference between AI and ML?', 'English'], ['Python mein list aur tuple mein kya farq hai?', 'Roman Urdu'],
        ['Explain what RAG means', 'English'], ['Mujhe study plan banane mein madad karo', 'Roman Urdu']]
    }
};
let mode = 'docs', busy = false, ttsOn = false;

/* ---------- clock + greeting ---------- */
function tick() {
    const n = new Date(), h = n.getHours();
    $('clock').textContent = n.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false }) +
        ' · ' + n.toLocaleDateString([], { weekday: 'short', day: 'numeric', month: 'short' });
    $('greeting').textContent = h < 12 ? 'Good morning.' : h < 18 ? 'Good afternoon.' : 'Good evening.';
}
tick(); setInterval(tick, 30000);

/* ---------- toast ---------- */
let toastTimer;
function notify(msg) {
    const t = $('toast'); t.textContent = msg; t.classList.add('show');
    clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove('show'), 2600);
}

/* ---------- navigation ---------- */
document.querySelectorAll('.nav-item').forEach(btn => btn.addEventListener('click', () => {
    document.querySelectorAll('.nav-item').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
    btn.classList.add('active');
    $('view-' + btn.dataset.view).classList.add('active');
    if (btn.dataset.view === 'history') renderHistory();
}));

/* ---------- server health ---------- */
async function health() {
    let on = false;
    try { on = (await fetch('/health')).ok; } catch (_) { }
    [$('liveDot'), $('sideDot')].forEach(d => { d.style.background = on ? '#35e39a' : '#ff6482'; d.style.boxShadow = '0 0 10px ' + (on ? '#35e39a' : '#ff6482'); });
    $('liveText').textContent = on ? 'SYSTEM LIVE' : 'OFFLINE';
    $('sideTitle').textContent = on ? 'All systems online' : 'Server offline';
    $('sideSub').textContent = on ? 'Awaiting your question' : 'Start uvicorn first';
}
health(); setInterval(health, 15000);

/* ---------- text rendering (bold + inline citation pills) ---------- */
const isUrdu = s => /[\u0600-\u06FF]/.test(s);
function renderText(text, el) {
    el.textContent = '';
    text.split(/(\[[a-z0-9_]+,\s*p\d+\]|\*\*[^*]+\*\*)/gi).forEach(p => {
        let m;
        if ((m = p.match(/^\[([a-z0-9_]+),\s*p(\d+)\]$/i))) {
            const c = document.createElement('span'); c.className = 'cite';
            c.textContent = (DOCS[m[1]] || m[1]) + ' · p.' + m[2]; el.appendChild(c);
        } else if (p.startsWith('**') && p.endsWith('**') && p.length > 4) {
            const b = document.createElement('b'); b.textContent = p.slice(2, -2); el.appendChild(b);
        } else if (p) el.appendChild(document.createTextNode(p));
    });
}

/* ---------- text to speech ---------- */
let voices = [];
const JARVIS_PREF = [/ryan/i, /thomas/i, /george/i, /arthur/i, /oliver/i, /daniel/i, /google uk english male/i, /male/i];
const natural = v => /natural|online/i.test(v.name) ? 1 : 0;
function bestEnglish() {
    const gb = voices.filter(v => /^en-gb/i.test(v.lang)).sort((x, y) => natural(y) - natural(x));
    for (const re of JARVIS_PREF) { const v = gb.find(v => re.test(v.name)); if (v) return v; }
    return gb[0] || voices.find(v => /^en/i.test(v.lang)) || null;
}
function savedVoice() { try { return localStorage.getItem('buai_voice'); } catch (_) { return null; } }
function fillVoiceList() {
    const sel = $('voiceSel'); if (!sel) return;
    const en = voices.filter(v => /^en/i.test(v.lang))
        .sort((x, y) => (/^en-gb/i.test(y.lang) ? 1 : 0) - (/^en-gb/i.test(x.lang) ? 1 : 0) || natural(y) - natural(x));
    sel.textContent = '';
    en.forEach(v => { const o = document.createElement('option'); o.value = v.name; o.textContent = v.name.replace(/^Microsoft /, '') + ' (' + v.lang + ')'; sel.appendChild(o); });
    const pick = en.find(v => v.name === savedVoice()) || bestEnglish();
    if (pick) sel.value = pick.name;
}
if ('speechSynthesis' in window) {
    const load = () => { voices = speechSynthesis.getVoices(); fillVoiceList(); };
    load(); speechSynthesis.onvoiceschanged = load;
}
function pickVoice(lang) {
    if (lang === 'English') {
        return voices.find(v => v.name === ($('voiceSel') && $('voiceSel').value)) || bestEnglish();
    }
    for (const p of ['ur-pk', 'ur', 'hi-in', 'hi']) { const v = voices.find(v => v.lang.toLowerCase().startsWith(p)); if (v) return v; }
    return null;
}
function speak(text, lang) {
    if (!('speechSynthesis' in window)) { notify('Speech output is not supported in this browser.'); return; }
    speechSynthesis.cancel();
    const clean = text.replace(/\[[^\]]*\]/g, '').replace(/\*\*/g, '').trim();
    if (!clean) return;
    const u = new SpeechSynthesisUtterance(clean);
    const v = pickVoice(lang);
    if (v) { u.voice = v; u.lang = v.lang; } else u.lang = lang === 'English' ? 'en-GB' : 'ur-PK';
    if (lang === 'English') { u.rate = 0.95; u.pitch = 0.9; }  // calm, slightly deeper, butler-like delivery
    u.onstart = () => { $('coreSmall').textContent = 'SPEAKING...'; $('assistantStatus').textContent = 'Speaking...'; $('wave').classList.remove('idle'); };
    u.onend = u.onerror = () => { if (!busy) setBusy(false); };
    speechSynthesis.speak(u);
}
$('ttsBtn').addEventListener('click', () => {
    ttsOn = !ttsOn;
    $('ttsBtn').classList.toggle('off', !ttsOn);
    if (!ttsOn && 'speechSynthesis' in window) speechSynthesis.cancel();
    notify(ttsOn ? 'Spoken replies: ON' : 'Spoken replies: OFF');
});

/* ---------- messages ---------- */
function addMsg(role, text, extra = {}) {
    $('empty')?.remove();
    const m = document.createElement('div');
    m.className = 'msg ' + role + (extra.err ? ' err' : '');
    const b = document.createElement('div');
    b.className = 'bubble' + (isUrdu(text) ? ' rtl' : '');
    renderText(text, b); m.appendChild(b);

    if (role === 'bot' && !extra.err) {
        const a = document.createElement('div'); a.className = 'acts';
        const sp = document.createElement('button'); sp.textContent = '🔊'; sp.title = 'Listen';
        sp.onclick = () => speak(text, extra.lang || 'English');
        a.appendChild(sp);
        if (extra.general) { const t = document.createElement('span'); t.className = 'tag'; t.textContent = 'GENERAL ANSWER · NOT VERIFIED'; a.appendChild(t); }
        m.appendChild(a);
    }
    $('messages').appendChild(m);
    $('messages').scrollTop = $('messages').scrollHeight;
    return m;
}

function setBusy(on) {
    $('wave').classList.toggle('idle', !on);
    $('coreSmall').textContent = on ? 'THINKING...' : 'READY TO ASSIST';
    $('assistantStatus').textContent = on ? (mode === 'docs' ? 'Searching official documents...' : 'Thinking...') : 'Standing by for your question';
    $('sendBtn').disabled = on;
}

/* ---------- stats + history ---------- */
let count = 0, totalSec = 0;
function updateStats(sec) {
    count++; totalSec += sec;
    const avg = totalSec / count;
    $('qCount').textContent = count;
    $('avgTime').textContent = avg.toFixed(1) + 's';
    $('avgBar').style.width = Math.min(avg / 15 * 100, 100) + '%';
}
function loadHistory() { try { return JSON.parse(localStorage.getItem('buai_hist') || '[]'); } catch (_) { return []; } }
function saveHistory(q) {
    try {
        const h = loadHistory().filter(x => x.q !== q);
        h.unshift({ q, t: Date.now() });
        localStorage.setItem('buai_hist', JSON.stringify(h.slice(0, 30)));
    } catch (_) { }
}
function renderHistory() {
    const box = $('histList'), h = loadHistory();
    box.textContent = '';
    if (!h.length) { box.innerHTML = '<div style="padding:18px 0;color:#7e9eaf;font-size:12px">No questions asked yet.</div>'; return; }
    h.forEach(x => {
        const b = document.createElement('button');
        const a = document.createElement('div'); a.textContent = x.q;
        const s = document.createElement('span'); s.textContent = new Date(x.t).toLocaleString([], { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
        b.append(a, s);
        b.onclick = () => { document.querySelector('[data-view="assistant"]').click(); ask(x.q); };
        box.appendChild(b);
    });
}

/* ---------- ask ---------- */
async function ask(text, opts = {}) {
    text = (text || $('commandInput').value).trim();
    if (busy) return;
    if (text.length < 2) { notify('Please enter at least 2 characters.'); return; }
    if ('speechSynthesis' in window) speechSynthesis.cancel();
    busy = true; setBusy(true);
    $('commandInput').value = '';
    addMsg('user', text); saveHistory(text);

    const t = document.createElement('div');
    t.className = 'msg bot';
    t.innerHTML = '<div class="bubble typing"><i></i><i></i><i></i></div>';
    $('messages').appendChild(t); $('messages').scrollTop = $('messages').scrollHeight;

    const askedMode = mode;
    try {
        const r = await fetch('/ask', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: text, k: 5, mode: askedMode, ...(opts.replyLang ? { reply_language: opts.replyLang } : {}) })
        });
        t.remove();
        if (r.status === 422) addMsg('bot', 'Your question must be between 2 and 500 characters.', { err: true });
        else if (!r.ok) addMsg('bot', 'The server returned an error. Please try again shortly.', { err: true });
        else {
            const d = await r.json();
            addMsg('bot', d.answer, { general: askedMode === 'general', lang: d.language });
            updateStats(Number(d.seconds) || 0);
            busy = false; setBusy(false);
            if (opts.viaVoice || ttsOn) speak(d.answer, d.language);
        }
    } catch (_) {
        t.remove();
        addMsg('bot', 'Could not reach the server. Make sure uvicorn is running.', { err: true });
    }
    busy = false;
    if (!speechSynthesis.speaking) setBusy(false);
    $('commandInput').focus();
}

$('commandForm').addEventListener('submit', e => { e.preventDefault(); ask(); });

/* ---------- empty state + mode switch ---------- */
function emptyState() {
    const M = MODES[mode];
    const d = document.createElement('div'); d.className = 'empty'; d.id = 'empty';
    d.innerHTML = '<h4></h4><p></p><div class="action-grid"></div>';
    d.querySelector('h4').textContent = M.heading;
    d.querySelector('p').textContent = M.text;
    const g = d.querySelector('.action-grid');
    M.examples.forEach(([q, lang]) => {
        const b = document.createElement('button'); b.className = 'action';
        const bb = document.createElement('b'); bb.textContent = q;
        const sm = document.createElement('small'); sm.textContent = lang;
        b.append(bb, sm); b.onclick = () => ask(q); g.appendChild(b);
    });
    return d;
}
function resetChat() { $('messages').innerHTML = ''; $('messages').appendChild(emptyState()); }

document.querySelectorAll('#modeSeg button').forEach(btn => btn.addEventListener('click', () => {
    if (busy || btn.dataset.mode === mode) return;
    mode = btn.dataset.mode;
    document.querySelectorAll('#modeSeg button').forEach(b => b.classList.toggle('on', b === btn));
    $('chatTitle').textContent = MODES[mode].title;
    $('commandInput').placeholder = MODES[mode].placeholder;
    if ($('empty')) resetChat();
    notify(mode === 'docs' ? 'Official docs mode: answers come from verified documents' : 'General chat mode: answers are NOT verified against documents');
}));
$('clearBtn').addEventListener('click', () => { if ('speechSynthesis' in window) speechSynthesis.cancel(); resetChat(); notify('Chat cleared'); });
resetChat(); $('commandInput').focus();

/* ---------- voice input (Chrome / Edge) ---------- */
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const mic = $('micButton'), langBtn = $('langBtn');
const VOICE = [['EN', 'en-US'], ['UR', 'ur-PK']];
let vIdx = 0;
langBtn.addEventListener('click', () => {
    vIdx = (vIdx + 1) % VOICE.length;
    langBtn.textContent = VOICE[vIdx][0];
    notify('Voice language: ' + (VOICE[vIdx][0] === 'EN' ? 'English' : 'Urdu'));
});
if (SR) {
    const rec = new SR();
    rec.interimResults = false;
    mic.addEventListener('click', () => {
        if (busy) return;
        if ('speechSynthesis' in window) speechSynthesis.cancel();
        rec.lang = VOICE[vIdx][1];
        try { rec.start(); } catch (_) { notify('Voice input is already active.'); }
    });
    rec.onstart = () => { mic.classList.add('listening'); $('assistantStatus').textContent = 'Listening...'; $('coreSmall').textContent = 'LISTENING...'; };
    // Urdu voice gives Urdu script, but the reply should be in Roman Urdu. Voice questions get spoken replies.
    rec.onresult = e => ask(e.results[0][0].transcript, { viaVoice: true, replyLang: VOICE[vIdx][0] === 'UR' ? 'Roman Urdu' : null });
    rec.onerror = () => notify('Voice recognition failed. Please try typing instead.');
    rec.onend = () => { mic.classList.remove('listening'); if (!busy) setBusy(false); };
} else {
    mic.addEventListener('click', () => notify('Voice input is not supported in this browser. Use Chrome or Edge.'));
}

/* ---------- voice picker ---------- */
$('voiceSel').addEventListener('change', () => {
    try { localStorage.setItem('buai_voice', $('voiceSel').value); } catch (_) { }
    speak('Good evening. All systems are online and ready to assist.', 'English');
});