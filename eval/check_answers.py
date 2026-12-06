import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
cache = json.loads((ROOT / "eval" / "answers_cache.json").read_text(encoding="utf-8"))
res = json.loads((ROOT / "eval" / "answer_results.json").read_text(encoding="utf-8"))
qs = json.loads((ROOT / "eval" / "questions.json").read_text(encoding="utf-8"))
qs += json.loads((ROOT / "eval" / "questions_part2.json").read_text(encoding="utf-8"))
Q = {q["id"]: q for q in qs}


def show(i, n=170):
    q, c = Q[i], cache[str(i)]
    if q["lang"] == "Urdu":
        print(f"Q{i} (Urdu) -> eval\\answers_report.txt mein dekho")
    else:
        print(f"Q{i}: {q['q']}\n   {c['jawab'][:n].replace(chr(10), ' ')}")


print("== Citation miss ==")
for r in res:
    if r["gold"] and not r["cite_hit"]:
        show(r["id"], 250)

print("\n== Docs mein nahi (jawab 'maloom nahi' hona chahiye) ==")
for i in range(51, 61):
    show(i)

print("\n== Fact check (KG ke asli facts se) ==")
EXPECT = {1: "75", 7: "100,000", 31: "3.33", 32: "4.00", 33: "75,000"}
for i, s in EXPECT.items():
    ok = s in cache[str(i)]["jawab"]
    print(f"Q{i} expect '{s}': {'PASS' if ok else 'FAIL'}")
    