import json
import re

with open("data/processed/pages.json", encoding="utf-8") as f:
    pages = json.load(f)

# poori line sirf number ho: 1.18 ya 1.20.11
num_pattern = re.compile(r"^\d+\.\d+(\.\d+)?$")

for p in pages:
    if p["doc"] == "handbook_spring_2026" and p["page"] in (22, 25, 35):
        lines = [l.strip() for l in p["text"].split("\n")]
        print(p["page"], "-> first line:", repr(lines[0]))