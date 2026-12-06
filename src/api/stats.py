import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter

# kg_data import ke liye src/kg path mein ho
ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "src" / "kg"))
from kg_data import SUBJECT_KEYWORDS, TRIPLES  # noqa: E402

router = APIRouter()

CHUNKS_PATH = ROOT / "data" / "processed" / "chunks.json"
PAGES_PATH = ROOT / "data" / "processed" / "pages.json"
CHROMA_DIR = ROOT / "data" / "chroma"

LANGUAGES = ["English", "Roman Urdu", "Urdu"]

# Dikhane ka naam aur type. Type ka faisla Daniyal ka hai, chaho to badal do.
DOC_META = {
    "handbook_spring_2026": ("Student Handbook (Spring 2026)", "POLICY"),
    "admission_policy": ("Admission Policy", "POLICY"),
    "anti_plagiarism_2023": ("Anti-Plagiarism Policy 2023", "POLICY"),
    "drug_handbook_2026": ("Drug Handbook 2026", "POLICY"),
    "prospectus_2026": ("Prospectus 2026", "INFO"),
}


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _chroma_count():
    """Asli Chroma count. Na mile to None (UI 'unavailable' dikhaye)."""
    try:
        import chromadb

        client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        return client.get_collection("bahria").count()
    except Exception:
        return None


def _last_indexed():
    """Chroma ki sqlite file ka asli modified time, warna None."""
    f = CHROMA_DIR / "chroma.sqlite3"
    target = f if f.exists() else (CHROMA_DIR if CHROMA_DIR.exists() else None)
    if target is None:
        return None
    ts = os.path.getmtime(target)
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


@router.get("/stats")
def stats():
    chunks = _load(CHUNKS_PATH)
    docs = {c["doc_name"] for c in chunks}
    chroma = _chroma_count()
    return {
        "documents": len(docs),
        "chunks": chroma if chroma is not None else len(chunks),
        "chunks_in_index": chroma,
        "kg_facts": len(TRIPLES),
        "kg_subjects": len(SUBJECT_KEYWORDS),
        "languages": LANGUAGES,
        "indexing_status": "ready" if chroma else "unavailable",
        "last_indexed": _last_indexed(),
    }


@router.get("/documents")
def documents():
    chunks = _load(CHUNKS_PATH)
    pages = _load(PAGES_PATH)

    chunk_count = {}
    for c in chunks:
        chunk_count[c["doc_name"]] = chunk_count.get(c["doc_name"], 0) + 1

    page_count = {}
    for p in pages:
        name = p.get("doc") or p.get("doc_name")
        page_count[name] = page_count.get(name, 0) + 1

    out = []
    for name in sorted(chunk_count):
        title, dtype = DOC_META.get(name, (name.replace("_", " ").title(), "INFO"))
        out.append(
            {
                "doc_name": name,
                "title": title,
                "type": dtype,
                "chunks": chunk_count[name],
                "pages": page_count.get(name),
            }
        )
    return out