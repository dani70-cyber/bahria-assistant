import os
import sys
import threading
import time

from fastapi import FastAPI
from pydantic import BaseModel, Field

# answer.py src/rag mein hai. Import karte hi bge-m3 aur Chroma load hote hain (aik dafa)
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "rag"))
from answer import answer  # noqa: E402
from lang import detect_language  # noqa: E402

app = FastAPI(title="Bahria University Smart Assistant", version="0.1")

# Aik waqt mein aik sawal: LLM ke per-minute limits aur model thread-safety ke liye
_lock = threading.Lock()


class AskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=500)
    k: int = Field(5, ge=1, le=10)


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


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    question = req.question.strip()
    start = time.time()
    with _lock:
        text, chunks, facts, used = answer(question, k=req.k)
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
        language=detect_language(question),
        kg_facts=len(facts),
        model=used,
        seconds=seconds,
    )