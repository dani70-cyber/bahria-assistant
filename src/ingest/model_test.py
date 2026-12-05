import json
import time
import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-m3"

QUESTIONS = [
    "What is the Financial Assistance Scholarship?",
    "Merit scholarship kitni milti hai?",
    "plagiarism ki saza kya hai?",
    "attendance ki shart kya hai?",
    "BUMDC mein MBBS ke first position ko kitna scholarship milta hai?",
]

with open("data/processed/chunks.json", encoding="utf-8") as f:
    chunks = json.load(f)
print("Chunks:", len(chunks))

model = SentenceTransformer(MODEL_NAME)

texts = [c["section_title"] + "\n" + c["text"] for c in chunks]
start = time.time()
embeddings = model.encode(texts, batch_size=16, show_progress_bar=False, normalize_embeddings=True)
print("Shape:", embeddings.shape, "| Time:", round(time.time() - start, 1), "sec")

for q in QUESTIONS:
    q_emb = model.encode(q, normalize_embeddings=True)
    scores = embeddings @ q_emb
    top3 = np.argsort(scores)[::-1][:3]
    print("\nSawal:", q)
    for i in top3:
        c = chunks[i]
        print(f"  {scores[i]:.3f} | {c['doc_name']} | p{c['page']} | {c['section_title']}")