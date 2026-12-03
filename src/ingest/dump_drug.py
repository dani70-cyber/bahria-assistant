import json
pages = json.load(open("data/processed/pages.json", encoding="utf-8"))
with open("drug_dump.txt", "w", encoding="utf-8") as f:
    for p in pages:
        if p["doc"] == "drug_handbook_2026":
            f.write(f"=== PAGE {p['page']} ===\n{p['text']}\n")