import json
import random

DOC = "admission_policy"

with open("data/processed/chunks.json", "r", encoding="utf-8") as f:
    chunks = json.load(f)

mine = [c for c in chunks if c["doc_name"] == DOC]

def show(c):
    print("=" * 60)
    print("ID:", c["chunk_id"], "| Page:", c["page"], "| Len:", len(c["text"]))
    print("Title:", c["section_title"])
    print("-" * 60)
    print(c["text"][:400])

print(">>> CHAPTER wala chunk")
for c in mine:
    if "CHAPTER" in c["text"]:
        pos = c["text"].find("CHAPTER")
        print("ID:", c["chunk_id"], "| Page:", c["page"], "| Title:", c["section_title"])
        print("CHAPTER ke aas paas:", c["text"][max(0, pos - 80):pos + 80])

print()
print(">>> 13.14 / 3.13 wale chunks")
for c in mine:
    if c["section_title"].startswith("13.14") or c["section_title"].startswith("3.13"):
        show(c)

print()
print(">>> 3 random chunks")
for c in random.sample(mine, 3):
    show(c)