import json
import random

with open("data/processed/chunks.json", "r", encoding="utf-8") as f:
    chunks = json.load(f)

for c in random.sample(chunks, 5):
    print("=" * 60)
    print("ID:", c["chunk_id"], "| Page:", c["page"])
    print("Title:", c["section_title"])
    print("-" * 60)
    print(c["text"][:600])