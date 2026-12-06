import chromadb
from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-m3"
CHROMA_PATH = "data/chroma"
COLLECTION_NAME = "bahria"

model = SentenceTransformer(MODEL_NAME)
client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = client.get_collection(COLLECTION_NAME)


def retrieve(question, k=5):
    """Purana: sirf bge-m3 (muqabla ke liye)."""
    q_emb = model.encode(question, normalize_embeddings=True).tolist()
    res = collection.query(query_embeddings=[q_emb], n_results=k)

    results = []
    for cid, text, meta, dist in zip(
        res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0]
    ):
        results.append(
            {
                "chunk_id": cid,
                "score": round(1 - dist, 3),
                "doc_name": meta["doc_name"],
                "page": meta["page"],
                "section_title": meta["section_title"],
                "text": text,
            }
        )
    return results