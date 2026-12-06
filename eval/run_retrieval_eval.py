import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src" / "rag"))

import retrieve as R  # noqa: E402

QUESTIONS = json.loads((ROOT / "eval" / "questions.json").read_text(encoding="utf-8"))
QUESTIONS += json.loads((ROOT / "eval" / "questions_part2.json").read_text(encoding="utf-8"))
CONFIGS = {"dense_only": 0.0, "hybrid": 1.0}  # BM25_WEIGHT
R.BM25_POOL = 20
K = 5


def first_hit(results, gold):
    """Sahi (doc, page) top-k mein kis number par aaya (page +-1 chalta hai)."""
    for pos, r in enumerate(results, 1):
        for doc, page in gold:
            if r["doc_name"] == doc and abs(int(r["page"]) - page) <= 1:
                return pos
    return None


report = {}
for name, w in CONFIGS.items():
    R.BM25_WEIGHT = w
    rows = []
    for item in QUESTIONS:
        if not item["gold"]:
            continue
        pos = first_hit(R.retrieve(item["q"], k=K), item["gold"])
        rows.append({"id": item["id"], "lang": item["lang"], "q": item["q"], "rank": pos})
    report[name] = rows

print(f"\nTop-{K} retrieval | page +-1 tolerance | sawal: {len(report['dense_only'])}")
print(f"{'CONFIG':<12} {'LANG':<11} {'HIT@5':>7} {'MRR':>6}")
langs = ["English", "Roman Urdu", "Urdu", "ALL"]
for name, rows in report.items():
    for lang in langs:
        sub = [r for r in rows if lang == "ALL" or r["lang"] == lang]
        hits = sum(1 for r in sub if r["rank"])
        mrr = sum(1 / r["rank"] for r in sub if r["rank"]) / len(sub)
        print(f"{name:<12} {lang:<11} {hits:>3}/{len(sub):<3} {mrr:>6.2f}")

print("\nMiss (top-5 mein sahi chunk nahi aaya):")
for name, rows in report.items():
    miss = [r["id"] for r in rows if not r["rank"]]
    print(f"  {name}: {miss}")

out = ROOT / "eval" / "retrieval_results.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("\nSaved:", out)