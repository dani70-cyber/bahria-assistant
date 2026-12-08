import os
import sys
import threading
import time
from pathlib import Path
from typing import Optional

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# answer.py src/rag mein hai. Import karte hi bge-m3 aur Chroma load hote hain (aik dafa)
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "rag"))
from answer import answer, LANG_RULE  # noqa: E402
from llm import generate  # noqa: E402
from lang import detect_language  # noqa: E402
from actions import try_attendance  # noqa: E402  (src/api/actions.py: attendance calculator)
from leave import try_leave  # noqa: E402  (src/api/leave.py: leave application draft)

app = FastAPI(title="Bahria University Smart Assistant", version="0.1")

# Aik waqt mein aik sawal: LLM ke per-minute limits aur model thread-safety ke liye
_lock = threading.Lock()
from stats import router as stats_router  # noqa: E402
app.include_router(stats_router)

class AskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=500)
    k: int = Field(5, ge=1, le=10)
    # Optional: jawab ki zabaan zabardasti set karne ke liye (voice input se Roman Urdu)
    reply_language: Optional[str] = Field(None, pattern="^(English|Roman Urdu|Urdu)$")
    # docs = sirf official documents (RAG + KG), general = aam chatbot jawab
    mode: str = Field("docs", pattern="^(docs|general)$")


class Source(BaseModel):
    doc_name: str
    page: int
    section_title: str
    score: float


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]
    language: str
    kg_facts: int
    model: str
    seconds: float
    mode: str = "docs"
    route: str = "policy"   # policy (RAG) | attendance | leave | general


def general_prompt(language):
    """General mode: documents ke bagair, aam helpful jawab."""
    return (
        "You are BUAI, a friendly and helpful assistant for university students. "
        "Answer clearly in at most 5 short sentences. Use no markdown at all: plain text only. "
        "Do not state Bahria University fees, rules, deadlines or policies; if asked about them, "
        "tell the user to switch to Official docs mode. "
        + LANG_RULE[language]
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    question = req.question.strip()
    start = time.time()

    if req.mode == "general":
        language = req.reply_language or detect_language(question)
        with _lock:
            text, used = generate(general_prompt(language), question, question)
        seconds = round(time.time() - start, 2)
        print(f"[ask:general] {seconds}s | {used} | {question[:80]}")
        return AskResponse(
            answer=text, sources=[], language=language, kg_facts=0,
            model=used, seconds=seconds, mode="general", route="general",
        )

    # ---- Router: leave draft -> attendance calculator -> warna neeche RAG ----
    language = req.reply_language or detect_language(question)

    with _lock:
        draft = try_leave(question, language, generate)
    if draft is not None:
        text, used, language = draft
        seconds = round(time.time() - start, 2)
        print(f"[ask:leave] {seconds}s | {used} | {question[:80]}")
        return AskResponse(
            answer=text, sources=[], language=language, kg_facts=0,
            model=used, seconds=seconds, mode="docs", route="leave",
        )

    calc = try_attendance(question, language)
    if calc is not None:
        seconds = round(time.time() - start, 2)
        print(f"[ask:attendance] {seconds}s | calculator | {question[:80]}")
        return AskResponse(
            answer=calc, sources=[], language=language, kg_facts=0,
            model="calculator", seconds=seconds, mode="docs", route="attendance",
        )

    with _lock:
        text, chunks, facts, used = answer(question, k=req.k, reply_language=req.reply_language)
    seconds = round(time.time() - start, 2)

    print(f"[ask] {seconds}s | {used} | kg={len(facts)} | {question[:80]}")

    # Same (doc, page) dobara na aaye
    seen = set()
    sources = []
    for c in chunks:
        key = (c["doc_name"], c["page"])
        if key in seen:
            continue
        seen.add(key)
        sources.append(
            Source(
                doc_name=c["doc_name"],
                page=c["page"],
                section_title=c["section_title"],
                score=c["score"],
            )
        )

    return AskResponse(
        answer=text,
        sources=sources,
        language=req.reply_language or detect_language(question),
        kg_facts=len(facts),
        model=used,
        seconds=seconds,
    )


# ---- Web UI (web/ folder: index.html, style.css, script.js) ----
# Yeh sab routes ke BAAD rahe, taake /ask aur /health pehle match hon.
WEB_DIR = Path(__file__).resolve().parents[2] / "web"


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(WEB_DIR / "index.html")


app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")