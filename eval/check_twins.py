import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src" / "rag"))

import retrieve as R  # noqa: E402

TWINS = [
    "What acts are prohibited on campus?",
    "What is the address of the Lahore campus?",
    "Where is Bahria University Lahore campus located?",
]

for q in TWINS:
    print("\nSAWAL:", q)
    for r in R.retrieve(q, k=5):
        print(f"  id {r['chunk_id']:>4} | {r['score']} | {r['doc_name'][:20]:<20} | p{r['page']:<4} | {r['section_title'][:45]}")