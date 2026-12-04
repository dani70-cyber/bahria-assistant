import json

DOC = "prospectus_2026"
PAGES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
with open("data/processed/pages.json", "r", encoding="utf-8") as f:
    pages = json.load(f)

for item in pages:
    if item["doc"] == DOC and item["page"] in PAGES:
        print("=" * 60)
        print("PAGE:", item["page"])
        print("-" * 60)
        # repr() se chhupe hue spaces aur \n bhi nazar aate hain
        for line in item["text"].split("\n")[:15]:
            print(repr(line))