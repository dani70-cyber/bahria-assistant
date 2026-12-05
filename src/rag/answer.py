import os
import sys
import time

import requests
from dotenv import load_dotenv

from retrieve import retrieve

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
# Pehla model asli hai, baqi fallback (pehla busy ho to agla aazmaya jata hai)
GEMINI_MODELS = ["gemini-4-hydrogen", "gemini-2.5-flash"]
URL_TEMPLATE = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
RETRIES = 3

SYSTEM_PROMPT = (
    "Tum Bahria University Smart Assistant ho. "
    "Sirf neeche diye gaye CONTEXT se jawab do. Apni taraf se kuch mat banao. "
    "Sirf wohi batao jo sawal mein poocha gaya hai. Extra qawaid ya ghair-zaroori tafseel mat likho. "
    "Jawab zyada se zyada 3-4 chhote jumlon mein do. "
    "Markdown bilkul istemal mat karo: koi ** ya * ya # nahi, sirf saada text. "
    "Har jumle ke baad citation sirf is shakal mein likho: [doc_name, p<page>]. "
    "Agar context mein jawab nahi hai to sirf yeh kaho: "
    "'Yeh maloom nahi, official documents mein nahi mila.' "
    "Jawab usi zabaan mein do jis mein sawal poocha gaya "
    "(English, Urdu ya Roman Urdu)."
)


def build_context(chunks):
    parts = []
    for c in chunks:
        header = f"[{c['doc_name']}, p{c['page']}] {c['section_title']}"
        parts.append(header + "\n" + c["text"])
    return "\n\n---\n\n".join(parts)


def call_gemini(model_name, user_msg):
    """Aik model ko RETRIES dafa try karta hai. (text, error) wapas deta hai."""
    last_error = ""
    for attempt in range(RETRIES):
        resp = requests.post(
            URL_TEMPLATE.format(model_name),
            headers={"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"},
            json={
                "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                "contents": [{"role": "user", "parts": [{"text": user_msg}]}],
                "generationConfig": {"temperature": 0.2},
            },
            timeout=90,
        )
        if resp.status_code == 200:
            data = resp.json()
            try:
                parts = data["candidates"][0]["content"]["parts"]
                return "".join(p.get("text", "") for p in parts), ""
            except (KeyError, IndexError):
                return "", "Khali jawab: " + str(data)
        last_error = f"{model_name} error {resp.status_code}: {resp.text}"
        if resp.status_code in (429, 500, 503):
            time.sleep(2 * (attempt + 1))
            continue
        break  # baqi errors (400, 404...) par retry bekar hai
    return "", last_error


def ask_llm(question, chunks):
    context = build_context(chunks)
    user_msg = f"CONTEXT:\n{context}\n\nSAWAL: {question}"

    errors = []
    for model_name in GEMINI_MODELS:
        text, error = call_gemini(model_name, user_msg)
        if text:
            return text
        errors.append(error)
    return "LLM error: " + " | ".join(errors)


def answer(question, k=5):
    chunks = retrieve(question, k=k)
    return ask_llm(question, chunks), chunks


if __name__ == "__main__":
    questions = sys.argv[1:] or [
        "plagiarism ki saza kya hai?",
        "attendance ki shart kya hai?",
        "BUMDC mein MBBS ke first position ko kitna scholarship milta hai?",
    ]
    for q in questions:
        text, chunks = answer(q)
        print("\nSawal:", q)
        print("Jawab:", text)
        print("Sources:", ", ".join(f"{c['doc_name']} p{c['page']}" for c in chunks))