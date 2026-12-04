import json

DOC = "prospectus_2026"
START = 11
END = 80

with open("data/processed/pages.json", encoding="utf-8") as f:
    pages = json.load(f)

for p in pages:
    if p["doc"] == DOC and START <= p["page"] <= END:
        lines = [l.strip() for l in p["text"].split("\n") if l.strip()]
        print(p["page"], "|", lines[:2], "| chars:", len(p["text"]))
        