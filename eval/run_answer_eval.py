import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src" / "rag"))
sys.path.append(str(ROOT / "src" / "kg"))

from answer import answer  # noqa: E402

DOCS = ["handbook_spring_2026", "admission_policy", "anti_plagiarism_2023",
        "drug_handbook_2026", "prospectus_2026"]
PAUSE = 5  # seconds, flash-lite 15/min ke liye
CACHE = ROOT / "eval" / "answers_cache.json"
NOT_FOUND = ["maloom nahi", "malum nahi", "not found", "does not contain", "no information",
             "not mentioned", "not available in", "cannot find", "معلوم نہیں", "موجود نہیں"]

Q = json.loads((ROOT / "eval" / "questions.json").read_text(encoding="utf-8"))
Q += json.loads((ROOT / "eval" / "questions_part2.json").read_text(encoding="utf-8"))
cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}


def cited(text):
    """Jawab ke [..] brackets se (doc, page) nikalo."""
    out = set()
    for b in re.findall(r"\[([^\]]+)\]", text):
        docs = [d for d in DOCS if d in b]
        pages = [int(p) for p in re.findall(r"p(\d+)", b)]
        out |= {(d, p) for d in docs for p in pages}
    return out


# 1) jawab lo (cache mein ho to dobara nahi)
for item in Q:
    key = str(item["id"])
    if key in cache:
        continue
    try:
        t = time.time()
        jawab, chunks, kg, model = answer(item["q"])
        n_kg = len(kg.splitlines()) if isinstance(kg, str) else len(kg)
        cache[key] = {"jawab": jawab, "model": model, "kg_facts": n_kg,
                      "sources": [(c["doc_name"], int(c["page"])) for c in chunks],
                      "seconds": round(time.time() - t, 2)}
        CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Q{item['id']} done | {model} | {cache[key]['seconds']}s")
    except Exception as e:  # error cache nahi hota, dobara chalane par phir koshish
        print(f"Q{item['id']} ERROR: {type(e).__name__}: {str(e)[:80]}")
    time.sleep(PAUSE)

# 2) report
rows, lines = [], []
for item in Q:
    c = cache.get(str(item["id"]))
    if not c:
        continue
    gold = item["gold"]
    cites = cited(c["jawab"])
    hit = None
    if gold:
        hit = any(d == gd and abs(p - gp) <= 1 for (d, p) in cites for gd, gp in gold)
    nf = any(m in c["jawab"].lower() for m in NOT_FOUND)
    rows.append({"id": item["id"], "lang": item["lang"], "gold": bool(gold),
                 "cite_hit": hit, "not_found": nf, "sec": c["seconds"], "model": c["model"]})
    lines.append(f"Q{item['id']} [{item['lang']}] gold={gold}\n  SAWAL: {item['q']}\n  JAWAB: {c['jawab']}\n"
                 f"  cite_hit={hit} not_found={nf} model={c['model']} {c['seconds']}s\n")

(ROOT / "eval" / "answers_report.txt").write_text("\n".join(lines), encoding="utf-8")
(ROOT / "eval" / "answer_results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

g = [r for r in rows if r["gold"]]
u = [r for r in rows if not r["gold"]]
print(f"\nJawab mile: {len(rows)}/{len(Q)}")
print(f"Citation sahi (gold sawal): {sum(1 for r in g if r['cite_hit'])}/{len(g)}")
for lang in ["English", "Roman Urdu", "Urdu"]:
    s = [r for r in g if r["lang"] == lang]
    print(f"  {lang:<11} {sum(1 for r in s if r['cite_hit'])}/{len(s)}")
print(f"'Maloom nahi' kaha (jin ka jawab docs mein nahi): {sum(1 for r in u if r['not_found'])}/{len(u)}")
print(f"Avg seconds: {sum(r['sec'] for r in rows) / max(len(rows), 1):.1f}")
models = {}
for r in rows:
    models[r["model"]] = models.get(r["model"], 0) + 1
print("Models:", models)