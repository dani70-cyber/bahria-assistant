import json

with open("data/processed/chunks.json", "r", encoding="utf-8") as f:
    chunks = json.load(f)

c = chunks[225]
print(c["section_title"])
print(repr(c["text"][-250:]))