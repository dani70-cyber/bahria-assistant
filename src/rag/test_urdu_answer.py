import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "kg"))

from answer import answer

Q = "حاضری کی شرط کیا ہے؟"

jawab, chunks, kg_facts, model = answer(Q)

n_kg = len(kg_facts.splitlines()) if isinstance(kg_facts, str) else len(kg_facts)
print("KG facts:", n_kg)
print("RAG chunks:", len(chunks))
print("Model:", model)
print("Sources:", [(c["doc_name"], c["page"]) for c in chunks])

# Urdu jawab terminal mein ulta/? dikh sakta hai, is liye file mein bhi likho
out = Path.home() / "Desktop" / "urdu_jawab.txt"
out.write_text(jawab, encoding="utf-8")
print("Jawab file mein:", out)