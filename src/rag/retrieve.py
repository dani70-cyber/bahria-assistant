import re

import chromadb
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-m3"
CHROMA_PATH = "data/chroma"
COLLECTION_NAME = "bahria"

N_CANDIDATES = 20  # har list se itne top chunks fusion mein jayenge
RRF_K = 60         # RRF ka standard constant
BM25_WEIGHT = 1.0  # BM25 ka vote dense ke barabar
BM25_POOL = 20     # BM25 se top 20

# Aam lafz jo BM25 ko bekar mein khenchte hain (English + Roman Urdu)
STOPWORDS = {
    "the", "a", "an", "is", "are", "of", "and", "to", "in", "for", "on", "what",
    "how", "does", "do", "my", "me", "i", "be", "or", "by", "with", "at", "as",
    "kya", "hai", "hain", "ki", "ka", "ke", "ko", "se", "me", "mein", "kitni",
    "kitna", "kitne", "kaise", "kab", "kon", "kaun", "aur", "ya", "to", "tha",
    "hota", "hoti", "hote", "ho", "bataen", "batao", "mujhe", "meri", "mera",
}


def tokenize(text):
    """Chhote harf, lafz alag (Urdu script bhi chalta hai), stopwords hata do."""
    words = re.findall(r"\w+", text.lower())
    return [w for w in words if w not in STOPWORDS]


# Model, Chroma aur BM25 sirf aik baar load/build hote hain (function ke bahar)
model = SentenceTransformer(MODEL_NAME)
client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = client.get_collection(COLLECTION_NAME)

_data = collection.get(include=["documents", "metadatas", "embeddings"])
IDS = _data["ids"]
DOCS = _data["documents"]
METAS = _data["metadatas"]

EMB = np.array(_data["embeddings"], dtype=np.float32)
EMB /= np.linalg.norm(EMB, axis=1, keepdims=True)

# BM25 title + text par (wahi jo embedding mein jata hai)
BM25 = BM25Okapi(
    [tokenize((m.get("section_title") or "") + " " + d) for m, d in zip(METAS, DOCS)]
)


def retrieve(question, k=5):
    """Hybrid: bge-m3 (matlab) + BM25 (asli lafz), RRF se mila kar top-k chunks."""
    # 1) Dense: cosine sab chunks se
    q_emb = model.encode(question, normalize_embeddings=True)
    cos = EMB @ q_emb
    dense_rank = np.argsort(-cos)[:N_CANDIDATES]

    # 2) BM25: sirf woh jin mein koi lafz match hua
    bm = BM25.get_scores(tokenize(question))
    bm_rank = [i for i in np.argsort(-bm)[:BM25_POOL] if bm[i] > 0]

    # 3) RRF: rank ke hisaab se score jodo
    fused = {}
    for rank, i in enumerate(dense_rank):
        fused[int(i)] = fused.get(int(i), 0) + 1 / (RRF_K + rank + 1)
    for rank, i in enumerate(bm_rank):
            fused[int(i)] = fused.get(int(i), 0) + BM25_WEIGHT / (RRF_K + rank + 1)

    top = sorted(fused, key=fused.get, reverse=True)[:k]

    results = []
    for i in top:
        meta = METAS[i]
        results.append(
            {
                "chunk_id": IDS[i],
                "score": round(float(cos[i]), 3),  # asli cosine, pehle jaisa
                "doc_name": meta["doc_name"],
                "page": meta["page"],
                "section_title": meta["section_title"],
                "text": DOCS[i],
            }
        )
    return results


if __name__ == "__main__":
    tests = [
        "attendance policy",
        "late fee kitni hai?",
        "plagiarism ki saza kya hai?",
        "GPA kaise calculate hota hai?",
        "attendance ki shart kya hai?",
        "probation kya hota hai?",
    ]
    for q in tests:
        print("\nSawal:", q)
        for r in retrieve(q, k=5):
            print(f"  id {r['chunk_id']} | {r['score']} | {r['doc_name']} | p{r['page']} | {r['section_title']}")