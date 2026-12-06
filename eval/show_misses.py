import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src" / "rag"))

import retrieve as R  # noqa: E402

Q = json.loads((ROOT / "eval" / "questions.json").read_text(encoding="utf-8"))
R.BM25_POOL = 20
R.BM25_WEIGHT = 0.0  # dense_only

for item in Q:
    if item["id"] not in (20, 25, 30):
        continue
    print(f"\nQ{item['id']} ({item['lang']}) gold = {item['gold']}")
    for r in R.retrieve(item["q"], k=5):
        print(f"  id {r['chunk_id']:>4} | {r['score']} | {r['doc_name'][:20]:<20} | p{r['page']:<4} | {r['section_title'][:45]}")