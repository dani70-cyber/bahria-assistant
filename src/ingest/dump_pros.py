import json

DOC = "prospectus_2026"
PAGES = [39]

with open("data/processed/pages.json", encoding="utf-8") as f:
    pages = json.load(f)

with open("prospectus_dump.txt", "w", encoding="utf-8") as out:
    for p in pages:
        if p["doc"] == DOC and p["page"] in PAGES:
            out.write(f"\n===== PAGE {p['page']} =====\n")
            out.write(p["text"] + "\n")

print("Done. prospectus_dump.txt bana.")