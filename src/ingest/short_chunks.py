import json

with open("data/processed/chunks.json", "r", encoding="utf-8") as f:
    chunks = json.load(f)

short = [c for c in chunks if len(c["text"]) < 150]

print("150 chars se chhote chunks:", len(short), "/", len(chunks))
print()
rest = [c for c in short if not c["section_title"].startswith("1.1.")]

print("Definitions ke ilawa chhote chunks:", len(rest))
print()
for c in rest[:15]:
    print(c["chunk_id"], "|", c["page"], "|", c["section_title"][:50], "|", len(c["text"]))