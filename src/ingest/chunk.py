import json
import re

# Printed page number pakarne ka pattern: sirf 1 se 3 digits
page_num_pattern = r"^\d{1,3}$"

# Section heading ka number: sirf number wali line, jaise 1.18 ya 1.20.11
num_pattern = r"^\d+\.\d+(\.\d+)?$"

# Inline subsection: number aur text aik hi line par
inline_pattern = r"^(\d+\.\d+\.\d+)\s+([A-Z].*)$"

# pages.json kholo aur load karo
with open("data/processed/pages.json", "r", encoding="utf-8") as f:
    pages = json.load(f)

# Tayyar chunks yahan jama honge
chunks = []
current_title = "Front"
current_text = ""
current_page = 0

for item in pages:
    doc = item["doc"]
    page = item["page"]
    text = item["text"]

    # Sirf handbook par kaam karo
    if doc != "handbook_spring_2026":
        continue

    # TOC aur chhote divider pages skip
    if page <= 10 or len(text) < 50:
        continue

    lines = text.split("\n")

    # Pehli line sirf page number ho to hata do
    if re.match(page_num_pattern, lines[0].strip()):
        lines = lines[1:]

    for i, line in enumerate(lines):
        line = line.strip()

        # Section heading: purana chunk save karo, naya shuru karo
        if re.match(num_pattern, line) and i + 1 < len(lines) and lines[i + 1][:1].isupper():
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

        # Inline subsection: purana chunk save karo, naya shuru karo
        m = re.match(inline_pattern, line)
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
        "doc_name": doc,
        "page": current_page,
        "section_title": current_title,
        "text": current_text.strip(),
        "chunk_id": len(chunks)
    })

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