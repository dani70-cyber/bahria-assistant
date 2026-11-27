import json
import re

# Printed page number pakarne ka pattern: sirf 1 se 3 digits
page_num_pattern = r"^\d{1,3}$"

# Section heading ka number: sirf number wali line, jaise 1.18 ya 1.20.11
num_pattern = r"^\d+\.\d+(\.\d+)?$"

# Inline subsection: number aur text aik hi line par (teen level)
inline_pattern = r"^(\d+\.\d+\.\d+)\s+([A-Z].*)$"

# Chapter ki line: jaise CHAPTER- 9
chapter_pattern = r"^CHAPTER\s*[-–]?\s*\d+"

# Admission policy ki do-level inline heading: jaise 3.15 Title
inline2_pattern = r"^(\d+\.\d+)\s+([A-Z].*)$"

# pages.json kholo aur load karo
with open("data/processed/pages.json", "r", encoding="utf-8") as f:
    pages = json.load(f)

# Tayyar chunks yahan jama honge
chunks = []
current_title = "Front"
current_text = ""
current_page = 0
current_doc = ""

for item in pages:
    doc = item["doc"]
    page = item["page"]
    text = item["text"]

    # Doc badla? Purana chunk save karo, state saaf karo
    if doc != current_doc:
        if current_text.strip():
            chunks.append({
                "doc_name": current_doc,
                "page": current_page,
                "section_title": current_title,
                "text": current_text.strip(),
                "chunk_id": len(chunks)
            })
        current_text = ""
        current_title = "Front"
        current_doc = doc

    # Sirf in do docs par kaam karo
    if doc not in ("handbook_spring_2026", "admission_policy"):
        continue

    # TOC/front matter skip (har doc ka apna hadd)
    if doc == "handbook_spring_2026" and (page <= 10 or len(text) < 50):
        continue
    if doc == "admission_policy" and (page <= 8 or len(text) < 50):
        continue

    lines = text.split("\n")

    # Header/page number hatao (har doc ka apna tareeqa)
    if doc == "handbook_spring_2026":
        if re.match(page_num_pattern, lines[0].strip()):
            lines = lines[1:]
    elif doc == "admission_policy":
        lines = lines[3:]

    for i, line in enumerate(lines):
        line = line.strip()

        # Chapter line: purana chunk save karo, yeh line chhod do
        if doc == "admission_policy" and re.match(chapter_pattern, line):
            if current_text.strip():
                chunks.append({
                    "doc_name": doc,
                    "page": current_page,
                    "section_title": current_title,
                    "text": current_text.strip(),
                    "chunk_id": len(chunks)
                })
            current_text = ""
            continue

        # Section heading: number alag line, agli line capital ya bracket se shuru
        if re.match(num_pattern, line) and i + 1 < len(lines) and (lines[i + 1][:1].isupper() or lines[i + 1][:1] == "("):
            if current_text.strip():
                chunks.append({
                    "doc_name": doc,
                    "page": current_page,
                    "section_title": current_title,
                    "text": current_text.strip(),
                    "chunk_id": len(chunks)
                })
            current_title = line + " " + lines[i + 1].strip()
            current_text = ""
            current_page = page
            continue

        # Inline subsection: number aur text aik hi line par
        m = re.match(inline_pattern, line)
        if not m and doc == "admission_policy":
            m = re.match(inline2_pattern, line)
        if m:
            if current_text.strip():
                chunks.append({
                    "doc_name": doc,
                    "page": current_page,
                    "section_title": current_title,
                    "text": current_text.strip(),
                    "chunk_id": len(chunks)
                })
            current_title = m.group(1) + " " + m.group(2)
            current_text = line
            current_page = page
            continue

        # Normal line: current chunk ke text mein jod do
        current_text = current_text + " " + line

# Aakhri chunk bhi save karo (loop ke baad, 0 spaces)
if current_text.strip():
    chunks.append({
        "doc_name": current_doc,
        "page": current_page,
        "section_title": current_title,
        "text": current_text.strip(),
        "chunk_id": len(chunks)
    })

# Faalto spaces saaf karo
for c in chunks:
    c["text"] = " ".join(c["text"].split())

# Bahut chhote chunks hatao (sirf heading, koi content nahi)
chunks = [c for c in chunks if len(c["text"]) >= 50]

# Bare chunks todne ki settings (characters mein)
MAX_CHARS = 3000
OVERLAP = 300

final_chunks = []

for c in chunks:
    t = c["text"]

    # Chhota chunk: jaisa hai waisa rakho
    if len(t) <= MAX_CHARS:
        final_chunks.append(c)
        continue

    # Bara chunk: overlap ke saath tukron mein todo
    start = 0
    part = 1
    while start < len(t):
        piece = t[start:start + MAX_CHARS]
        final_chunks.append({
            "doc_name": c["doc_name"],
            "page": c["page"],
            "section_title": c["section_title"] + " (part " + str(part) + ")",
            "text": piece,
            "chunk_id": 0
        })
        # Agar yeh tukra text ke aakhir tak pahunch gaya to ruk jao
        if start + MAX_CHARS >= len(t):
            break
        start = start + MAX_CHARS - OVERLAP
        part = part + 1

chunks = final_chunks

# chunk_id dobara 0 se number karo
for i, c in enumerate(chunks):
    c["chunk_id"] = i

print("Total chunks ab:", len(chunks))
print("Sab se bara:", max(len(c["text"]) for c in chunks))

# chunks ko file mein save karo
with open("data/processed/chunks.json", "w", encoding="utf-8") as f:
    json.dump(chunks, f, ensure_ascii=False, indent=2)

print("Saved:", len(chunks), "chunks")

# Check lines
print("Admission chunks:", len([c for c in chunks if c["doc_name"] == "admission_policy"]))
print("CHAPTER wale:", len([c for c in chunks if c["doc_name"] == "admission_policy" and "CHAPTER" in c["text"]]))