import retrieve_old
import retrieve as retrieve_new

QUESTIONS = [
    "attendance policy",
    "late fee kitni hai?",
    "plagiarism ki saza kya hai?",
    "GPA kaise calculate hota hai?",
    "attendance ki shart kya hai?",
    "probation kya hota hai?",
    "hostel ke qawaid kya hain?",
    "repeat course ka rule kya hai?",
]


def line(r):
    return f"{r['chunk_id']:>4} {r['doc_name'][:18]:<18} p{r['page']:<4} {r['section_title'][:40]}"


for q in QUESTIONS:
    old = retrieve_old.retrieve(q, k=5)
    new = retrieve_new.retrieve(q, k=5)
    old_ids = {r["chunk_id"] for r in old}
    new_ids = {r["chunk_id"] for r in new}

    print("\n" + "=" * 90)
    print("SAWAL:", q)
    print("-- PURANA (sirf bge-m3) --")
    for r in old:
        print("  " + ("   " if r["chunk_id"] in new_ids else "OUT") + " " + line(r))
    print("-- NAYA (hybrid BM25 + RRF) --")
    for r in new:
        print("  " + ("   " if r["chunk_id"] in old_ids else "NEW") + " " + line(r))