import os
import sys

# retrieve.py src/rag mein hai
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "rag"))
from retrieve import retrieve

K = 3
MAX_CHARS = 1800
OUT_FILE = "kg_dump.txt"

TOPICS = {
    "scholarships": [
        "scholarship types and eligibility",
        "scholarship amount and merit percentage",
    ],
    "attendance": [
        "attendance requirement percentage",
        "attendance shortage consequences",
    ],
    "plagiarism": [
        "plagiarism penalties",
        "plagiarism similarity percentage limit",
    ],
    "fee": [
        "tuition fee payment and installments",
        "fee refund and late payment fine",
        "fee per credit hour",
    ],
    "admission": [
        "admission eligibility criteria",
        "admission test and merit calculation",
        "documents required for admission",
    ],
    "grading": [
        "grading scale and grade points",
        "CGPA requirement and academic probation",
        "repeat course and grade improvement",
    ],
    "exams": [
        "mid term and final exam rules",
        "absent in exam and makeup",
        "rechecking of paper",
    ],
    "degree": [
        "credit hours required for graduation",
        "semester freeze and withdrawal",
    ],
    "discipline": [
        "student discipline and misconduct punishment",
        "drug use policy and penalty",
    ],
    "campus": [
        "Lahore campus address phone email",
    ],
}

# Command line se topic chunne ke liye: python src\kg\dump_topics.py fee admission
chosen = sys.argv[1:] or list(TOPICS.keys())

seen = set()
lines = []
for topic in chosen:
    if topic not in TOPICS:
        print("Topic nahi mila:", topic)
        continue
    lines.append("=" * 70)
    lines.append("TOPIC: " + topic)
    lines.append("=" * 70)
    for query in TOPICS[topic]:
        for r in retrieve(query, k=K):
            if r["chunk_id"] in seen:
                continue
            seen.add(r["chunk_id"])
            lines.append(f"\n--- id {r['chunk_id']} | {r['doc_name']} | p{r['page']} | {r['section_title']}")
            lines.append(r["text"][:MAX_CHARS])

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print("Topics:", ", ".join(chosen))
print("Unique chunks:", len(seen))
print("Likha gaya:", OUT_FILE)