import time

_T0 = time.time()   # startup time napne ke liye (imports + bge-m3 load)

import os
import sys

# retrieve.py aur llm.py isi folder (src/rag) mein hain, kg.py src/kg mein
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "kg"))
from retrieve import retrieve
from kg import query_kg, facts_to_text
from llm import generate
from lang import detect_language

STARTUP_SECONDS = round(time.time() - _T0, 1)

# Jawab na milne par har zabaan ka apna jumla
NOT_FOUND = {
    "English": "I don't know. This was not found in the official documents.",
    "Roman Urdu": "Yeh maloom nahi, official documents mein nahi mila.",
    "Urdu": "یہ معلوم نہیں، سرکاری دستاویزات میں نہیں ملا۔",
}

LANG_RULE = {
    "English": "Write the whole answer in English.",
    "Roman Urdu": (
        "Write the whole answer in Roman Urdu: Urdu written ONLY with English (Latin) letters. "
        "Never use Urdu/Arabic script and never use Hindi/Devanagari."
    ),
    "Urdu": (
        "Write the whole answer in Urdu using Urdu script. "
        "Keep the citations in English letters exactly as [doc_name, p<page>]."
    ),
}


def build_system_prompt(language):
    """System prompt English mein hai, taake model sawal ki zabaan mein hi jawab de."""
    return (
        "You are the Bahria University Smart Assistant. "
        "Answer ONLY from the KG FACTS and CONTEXT given below. Never invent anything. "
        "KG FACTS are clean and verified: use them first, and complete the answer from CONTEXT if needed. "
        "If two documents disagree (for example different amounts), state both, each with its own citation. "
        "Say only what the question asks. Do not add extra rules or unrelated details. "
        "Use at most 3-4 short sentences. "
        "Use no markdown at all: no ** or * or #, plain text only. "
        "After every sentence put the citation in exactly this form: [doc_name, p<page>]. "
        "If the answer is not in KG FACTS or CONTEXT, reply only with: '" + NOT_FOUND[language] + "' "
        + LANG_RULE[language]
    )


def build_context(chunks, max_chars=None):
    parts = []
    for c in chunks:
        header = f"[{c['doc_name']}, p{c['page']}] {c['section_title']}"
        text = c["text"][:max_chars] if max_chars else c["text"]
        parts.append(header + "\n" + text)
    return "\n\n---\n\n".join(parts)


def build_user_message(question, chunks, facts, max_chars=None):
    msg = ""
    if facts:
        msg += "KG FACTS:\n" + facts_to_text(facts) + "\n\n"
    msg += "CONTEXT:\n" + build_context(chunks, max_chars) + "\n\nQUESTION: " + question
    return msg


def answer(question, k=5, reply_language=None):
    """(jawab, chunks, kg_facts, istemal_hua_model) wapas deta hai."""
    language = reply_language or detect_language(question)
    system_prompt = build_system_prompt(language)
    t0 = time.time()
    facts = query_kg(question)            # KG: saaf facts (khali bhi ho sakte hain)
    t1 = time.time()
    chunks = retrieve(question, k=k)      # RAG: hamesha chalta hai
    t2 = time.time()
    user_msg = build_user_message(question, chunks, facts)
    # Chhota version (top-3 chunks, har chunk 1200 chars, 10 facts) Groq/local ke liye:
    # un ki token limit kam hai (Groq: 8K tokens/min)
    short_msg = build_user_message(question, chunks[:3], facts[:10], max_chars=1200)
    text, used = generate(system_prompt, user_msg, short_msg)   # Gemini -> Groq (-> NVIDIA/local)
    t3 = time.time()
    answer.last_timings = {"kg": t1 - t0, "retrieve": t2 - t1, "llm": t3 - t2}
    answer.last_language = language
    import re
    low = text.lower()
    refusal = ("maloom nahi" in low or "don't know" in low or "don’t know" in low
               or "not found in the official" in low or "معلوم نہیں" in text)
    if refusal and len(text) < 220:
        text = re.sub(r"\s*\[[^\]]*\]", "", text).strip()
    return text, chunks, facts, used


if __name__ == "__main__":
    questions = sys.argv[1:] or [
        "What is the late fee?",
        "late fee kitni hai?",
        "What is the attendance policy?",
        "attendance ki shart kya hai?",
        "اٹینڈنس کی شرط کیا ہے؟",
        "What is the weather today?",
    ]
    for q in questions:
        text, chunks, facts, used = answer(q)
        print("\nSawal:", q)
        print("Language:", answer.last_language, "| KG facts:", len(facts), "| RAG chunks:", len(chunks), "| Model:", used)
        tm = answer.last_timings
        print(f"Time: startup {STARTUP_SECONDS}s (sirf aik dafa) | kg {tm['kg']:.2f}s | retrieve {tm['retrieve']:.2f}s | llm {tm['llm']:.2f}s")
        print("Jawab:", text)
        print("Sources:", ", ".join(f"{c['doc_name']} p{c['page']}" for c in chunks))