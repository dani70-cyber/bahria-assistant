import json

DOC = "anti_plagiarism_2023"
PAGES = [17, 18, 19, 20, 23]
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