import { useCallback, useEffect, useState } from 'react'

const natural = v => (/natural|online/i.test(v.name) ? 1 : 0)
const gb = v => (/^en-gb/i.test(v.lang) ? 1 : 0)

function save(key, val) { try { localStorage.setItem(key, val) } catch { /* ignore */ } }
function load(key) { try { return localStorage.getItem(key) } catch { return null } }

export function useSpeech() {
    const supported = typeof window !== 'undefined' && 'speechSynthesis' in window
    const [speakingId, setSpeakingId] = useState(null)
    const [pulse, setPulse] = useState(0) // har bole gaye lafz par +1 (browser ka onboundary event)
    const [voices, setVoices] = useState([])
    const [voiceName, setVoiceName] = useState(() => load('buai_voice') || '')
    const [spokenOn, setSpokenOn] = useState(() => load('buai_tts') === '1')

    useEffect(() => {
        if (!supported) return
        const sync = () => {
            const en = speechSynthesis.getVoices()
                .filter(v => /^en/i.test(v.lang))
                .sort((a, b) => gb(b) - gb(a) || natural(b) - natural(a))
            setVoices(en)
        }
        sync()
        speechSynthesis.addEventListener('voiceschanged', sync)
        return () => { speechSynthesis.removeEventListener('voiceschanged', sync); speechSynthesis.cancel() }
    }, [supported])

    const activeVoice = voices.some(v => v.name === voiceName) ? voiceName : voices[0]?.name || ''

    const say = useCallback((id, text, lang, name) => {
        if (!supported) return
        speechSynthesis.cancel()
        const clean = text.replace(/\[[^\]]*\]/g, '').replace(/\*\*/g, '').trim()
        if (!clean) return
        const u = new SpeechSynthesisUtterance(clean)
        let v = null
        if (lang === 'English') {
            v = voices.find(x => x.name === name) || voices[0] || null
        } else {
            const all = speechSynthesis.getVoices()
            for (const p of ['ur-pk', 'ur', 'hi-in', 'hi']) {
                v = all.find(x => x.lang.toLowerCase().startsWith(p))
                if (v) break
            }
        }
        if (v) { u.voice = v; u.lang = v.lang }
        else u.lang = lang === 'English' ? 'en-GB' : 'ur-PK'
        if (lang === 'English') { u.rate = 0.95; u.pitch = 0.9 }
        const done = () => setSpeakingId(cur => (cur === id ? null : cur))
        u.onstart = () => setSpeakingId(id)
        u.onboundary = e => { if (e.name === 'word' || e.name === undefined) setPulse(p => p + 1) }
        u.onend = done
        u.onerror = done
        speechSynthesis.speak(u)
    }, [supported, voices])

    const speak = useCallback((id, text, lang) => say(id, text, lang, activeVoice), [say, activeVoice])

    const stop = useCallback(() => {
        if (supported) speechSynthesis.cancel()
        setSpeakingId(null)
    }, [supported])

    const setVoice = useCallback(name => {
        setVoiceName(name)
        save('buai_voice', name)
        say('sample', 'Good evening. All systems are online and ready to assist.', 'English', name)
    }, [say])

    const toggleSpoken = useCallback(() => {
        setSpokenOn(on => {
            save('buai_tts', on ? '0' : '1')
            return !on
        })
        if (supported) speechSynthesis.cancel()
    }, [supported])

    return { supported, speakingId, pulse, voices, activeVoice, setVoice, speak, stop, spokenOn, toggleSpoken }
}