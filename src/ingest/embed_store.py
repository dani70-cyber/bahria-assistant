import json
import time

import chromadb
from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-m3"
CHUNKS_PATH = "data/processed/chunks.json"
CHROMA_PATH = "data/chroma"
COLLECTION_NAME = "bahria"

TEST_QUESTIONS = [
    "What is the Financial Assistance Scholarship?",
    "Merit scholarship kitni milti hai?",
    "plagiarism ki saza kya hai?",
    "attendance ki shart kya hai?",
    "BUMDC mein MBBS ke first position ko kitna scholarship milta hai?",
]

# 1. Chunks load
with open(CHUNKS_PATH, encoding="utf-8") as f:
    chunks = json.load(f)
print("Chunks:", len(chunks))

# 2. Model load aur embed (bge-m3: koi prefix nahi)
model = SentenceTransformer(MODEL_NAME)
texts = [c["section_title"] + "\n" + c["text"] for c in chunks]

start = time.time()
embeddings = model.encode(texts, batch_size=16, show_progress_bar=False, normalize_embeddings=True)
print("Shape:", embeddings.shape, "| Time:", round(time.time() - start, 1), "sec")

# 3. ChromaDB: purani collection hata kar nayi banao (dobara run safe)
client = chromadb.PersistentClient(path=CHROMA_PATH)
try:
    client.delete_collection(COLLECTION_NAME)
except Exception:
    pass
collection = client.create_collection(
    name=COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"},
)

# 4. Store (chunk_id integer hai, Chroma ko string chahiye)
collection.add(
    ids=[str(c["chunk_id"]) for c in chunks],
    documents=[c["text"] for c in chunks],
    embeddings=embeddings.tolist(),
    metadatas=[
        {
            "doc_name": c["doc_name"],
            "page": c["page"],
            "section_title": c["section_title"],
        }
        for c in chunks
    ],
)
print("Chroma count:", collection.count())

# 5. Test queries (Chroma se top-3)
for q in TEST_QUESTIONS:
    q_emb = model.encode(q, normalize_embeddings=True).tolist()
    res = collection.query(query_embeddings=[q_emb], n_results=3)
    print("\nSawal:", q)
    for cid, meta, dist in zip(res["ids"][0], res["metadatas"][0], res["distances"][0]):
        print(f"  id {cid} | {round(1 - dist, 3)} | {meta['doc_name']} | p{meta['page']} | {meta['section_title']}")