import json
import re

with open("data/processed/pages.json", "r", encoding="utf-8") as f:
    pages = json.load(f)

DOC = "drug_handbook_2026"
SKIP_LINES = [
    "Bahria University",
    "Student Handbook on Drug, Tobacco and Alcohol Prevention & Control",
]
para_pattern = r"^(\d{1,2})\.(\s|$)"
SPECIAL = ["Message from the Honorable Rector", "Final Note to Students"]
MERGE = False
TITLE_FIX = {
    2: "Applicability",
    5: "Why Substance Use is Harmful",
    9: "Reporting Mechanism",
    12: "Penalties",
    15: "Important Contacts",
}


def is_page_number(line):
    line = line.strip()
    return line.isdigit() or bool(re.fullmatch(r"[ivx]+", line))


def split_long(text, size=3000, overlap=300):
    if len(text) <= size:
        return [text]
    parts = []
    start = 0
    while start < len(text):
        parts.append(text[start:start + size])
        if start + size >= len(text):
            break
        start += size - overlap
    return parts

def make_title(num, first_line):
    if num in TITLE_FIX:
        return TITLE_FIX[num]
    for sep in [":", "."]:
        pos = first_line.find(sep)
        if 0 < pos <= 60:
            return first_line[:pos].strip()
    return "Section " + str(num)


# 1) Saaf lines
all_lines = []
for item in pages:
    if item["doc"] != DOC or item["page"] <= 1:
        continue
    lines = [l.strip() for l in item["text"].split("\n")]
    lines = [l for l in lines if l != ""]
    if lines and is_page_number(lines[0]):
        lines = lines[1:]
    for l in lines:
        if l in SKIP_LINES:
            continue
        all_lines.append((l, item["page"]))

# 2) Chunks banana
chunks = []
current_text = ""
current_page = 2
current_title = "Message from the Honorable Rector"
current_num = 0
waiting_title = False


def flush():
    global current_text
    if current_text.strip():
        chunks.append({"page": current_page, "section_title": current_title, "text": current_text.strip()})
    current_text = ""


for line, page in all_lines:
    m = re.match(para_pattern, line)

    if line in SPECIAL:
        flush()
        current_title = line
        current_page = page
        waiting_title = False
        continue

    if m:
        flush()
        current_num = int(m.group(1))
        current_page = page
        rest = line[m.end(1) + 1:].strip()
        if rest:
            current_title = make_title(current_num, rest)
            current_text = rest
            waiting_title = False
        else:
            current_title = "Section " + str(current_num)
            waiting_title = True
        continue

    if waiting_title:
        current_title = make_title(current_num, line)
        waiting_title = False

    current_text = current_text + " " + line

flush()

# 3) Faltu spaces saaf
for c in chunks:
    c["text"] = " ".join(c["text"].split())

# 4) Size rule: <50 hatao, >3000 todo (300 overlap)
sized = []
for c in chunks:
    if len(c["text"]) < 50:
        continue
    for part in split_long(c["text"]):
        sized.append({"page": c["page"], "section_title": c["section_title"], "text": part})
chunks = sized

# 5) Metadata
for i, c in enumerate(chunks):
    c["doc_name"] = DOC
    c["chunk_id"] = i

# 6) Checks
print("Total chunks:", len(chunks))
print("\n=== Section titles ===")
for c in chunks:
    print(c["page"], "|", c["section_title"], "| len =", len(c["text"]))

print("\n=== Sabse bade 2 chunks ===")
for c in sorted(chunks, key=lambda x: len(x["text"]), reverse=True)[:2]:
    print(c["page"], c["section_title"], "| len =", len(c["text"]))

print("\n=== Section 12 (penalty table) ===")
for c in chunks:
    if c["section_title"].startswith("Penalties") or "Section 12" in c["section_title"]:
        print(c["text"])
        
# 7) Merge (backup ke saath)
if MERGE:
    path = "data/processed/chunks.json"
    with open(path, "r", encoding="utf-8") as f:
        all_chunks = json.load(f)
    all_chunks = [c for c in all_chunks if c.get("doc_name") != DOC]
    all_chunks.extend(chunks)
    for i, c in enumerate(all_chunks):
        c["chunk_id"] = i
    with open(path, "w", encoding="utf-8") as f:
        json.dump(all_chunks, f, ensure_ascii=False, indent=2)
    print("\nMerged. chunks.json total:", len(all_chunks))