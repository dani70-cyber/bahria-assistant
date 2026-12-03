import json
import re
import os
import shutil

with open("data/processed/pages.json", "r", encoding="utf-8") as f:
    pages = json.load(f)

DOC = "anti_plagiarism_2023"
LETTERHEAD = "HIGHER EDUCATION COMMISSION OF PAKISTAN"
MERGE =False  # pehle prints dekho, theek hon to True karo

para_pattern = r"^\d+\.$"
faq_pattern = r"^Q\d+\."
annex_pattern = r"^Annexure[\s\-]*(\d+)"


def is_page_number(line):
    line = line.strip()
    return line.isdigit() or bool(re.fullmatch(r"[ivx]+", line))


def is_caps_line(line):
    letters = [c for c in line if c.isalpha()]
    return len(letters) > 0 and line.isupper() and not re.match(para_pattern, line)


def special_title(line):
    """Returns (title, keep_line_in_text) ya None"""
    if line.lower().startswith("frequently asked"):
        return ("FREQUENTLY ASKED QUESTIONS (FAQS)", False)
    m = re.match(annex_pattern, line)
    if m:
        return ("ANNEXURE " + m.group(1), True)
    return None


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


# 1) Saaf lines: (line, page)
all_lines = []
for item in pages:
    if item["doc"] != DOC or item["page"] <= 2:
        continue
    lines = [l.strip() for l in item["text"].split("\n")]
    lines = [l for l in lines if l != ""]
    if lines and is_page_number(lines[0]):
        lines = lines[1:]
    for l in lines:
        all_lines.append((l, item["page"]))

# 2) Chunks banana
chunks = []
current_text = ""
current_page = 3
current_title = "List of Abbreviations"
new_title = ""
last_was_caps = False


def flush():
    global current_text
    if current_text.strip():
        chunks.append({"page": current_page, "section_title": current_title, "text": current_text.strip()})
    current_text = ""


for line, page in all_lines:
    if line == LETTERHEAD:
        continue

    caps = page > 3 and is_caps_line(line)

    if caps:
        if last_was_caps:
            new_title = new_title + " " + line
        else:
            new_title = line
        last_was_caps = True
        continue

    if last_was_caps:
        flush()
        current_title = new_title
        last_was_caps = False

    st = special_title(line)
    if st:
        flush()
        current_title = st[0]
        current_page = page
        if st[1]:
            current_text = line
        continue

    if re.match(para_pattern, line) or re.match(faq_pattern, line):
        flush()
        current_page = page
        if re.match(faq_pattern, line):
            current_text = line
        continue

    current_text = current_text + " " + line

flush()

# 3) Abbreviations (page 3) alag chunks
final_chunks = []
for c in chunks:
    if c["page"] == 3:
        parts = re.split(r"\s(?=[A-Za-z&]{2,6}:)", " " + c["text"])
        for p in parts:
            p = p.strip()
            if p.startswith("List of Abbreviations"):
                p = p.replace("List of Abbreviations", "", 1).strip()
            if p:
                final_chunks.append({"page": 3, "section_title": "List of Abbreviations", "text": p})
    else:
        final_chunks.append(c)
chunks = final_chunks

# 4) Faltu spaces saaf
for c in chunks:
    c["text"] = " ".join(c["text"].split())

# 5) Size rule: <50 hatao (page 3 mustasna), >3000 todo (300 overlap)
sized = []
for c in chunks:
    if c["page"] != 3 and len(c["text"]) < 50:
        continue
    for part in split_long(c["text"]):
        sized.append({"page": c["page"], "section_title": c["section_title"], "text": part})
chunks = sized

# 6) Metadata
for i, c in enumerate(chunks):
    c["doc_name"] = DOC
    c["chunk_id"] = i

# 7) Checks
print("Total chunks:", len(chunks))

print("\n=== Unique section titles ===")
seen = []
for c in chunks:
    if c["section_title"] not in seen:
        seen.append(c["section_title"])
for t in seen:
    print("-", t)

print("\n=== FAQ chunks ===")
faqs = [c for c in chunks if re.match(faq_pattern, c["text"])]
print("count:", len(faqs), "| title:", faqs[0]["section_title"] if faqs else None)

print("\n=== Annexure chunks ===")
for c in chunks:
    if c["section_title"].startswith("ANNEXURE"):
        print(c["page"], c["section_title"], "| len =", len(c["text"]))

print("\n=== Sabse bade 3 chunks ===")
for c in sorted(chunks, key=lambda x: len(x["text"]), reverse=True)[:3]:
    print(c["page"], c["section_title"], "| len =", len(c["text"]))

print("\n=== E&D ===")
for c in chunks:
    if c["page"] == 3 and c["text"].startswith("E&D"):
        print(c["text"])

# 8) Merge (backup ke saath)
if MERGE:
    path = "data/processed/chunks.json"
    backup = "data/processed/chunks_backup_703.json"
    if not os.path.exists(backup):
        shutil.copy(path, backup)
    with open(path, "r", encoding="utf-8") as f:
        all_chunks = json.load(f)
    all_chunks = [c for c in all_chunks if c.get("doc_name") != DOC]
    all_chunks.extend(chunks)
    for i, c in enumerate(all_chunks):
        c["chunk_id"] = i
    with open(path, "w", encoding="utf-8") as f:
        json.dump(all_chunks, f, ensure_ascii=False, indent=2)
    print("\nMerged. chunks.json total:", len(all_chunks))

print("\n=== Page 17 chunks ===")
for c in chunks:
    if c["page"] == 17:
        print(c["section_title"], "| len =", len(c["text"]))
        print(c["text"][-250:])
        print("---")