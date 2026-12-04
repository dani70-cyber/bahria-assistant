import json
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

DOC = "prospectus_2026"
MERGE = False # True sirf tab, jab test output theek lage

PAGES_PATH = "data/processed/pages.json"
CHUNKS_PATH = "data/processed/chunks.json"

MAX_CHARS = 3000
OVERLAP = 300
MIN_CHARS = 50

# narrative pages (scholarship 30-35 alag handle hote hain)
PAGE_TITLES = {
    25: "Lahore Campus",
    37: "Learning and Teaching Methods",
    38: "Career Office",
    42: "Business Incubation Centre",
    43: "Libraries",
    44: "International Linkages",
    45: "International Linkages",
    46: "Research at BU",
    49: "The BU Experience",
    50: "Sports at BU",
    51: "Music at BU",
    52: "Dramatics",
    53: "Well Being Center",
    54: "Student Support Centre",
}
SCHOLAR_PAGES = range(30, 36)

HEADER_WORDS = ["SCHOLARSHIPS/FEE CONCESSIONS", "WAIVERS/STUDENT LOANS"]

# page ke aakhir ki bikhri heading lines (output mein dekhi hui)
TAIL_DROP = {
    42: ["Networking", "Pertners"],
    43: ["Libraries"],
    46: ["Research at", "Bahria", "University"],
    49: ["The BU", "Experience"],
    52: ["Dramatics at", "Bahria University"],
    53: ["Trauma Therapy Unit (TTU)"],
}
# baqi pages ke liye: aakhri line yeh ho to hata do
GENERIC_TAIL = ["Facilities", "Pertners", "Learning & Teaching Methods:"]

# page 33 ke 2 tables ka order (PDF mein dekh kar confirm karna, ulta ho to swap)
TABLE_LABELS = ["A. MBBS Students", "B. BDS Students"]

# scholarship ki bina-number headings: (line ka shuru, title)
SUB_HEADINGS = [
    ("Introduction", "Introduction and Objectives"),
    ("Types of Scholarships Offered", "Types of Scholarships and Advance Merit Overview"),
    ("Advanced Merit Scholarship for Board", "Advanced Merit Scholarship for Board Toppers"),
    ("Advanced Merit Scholarship for Top", "Advanced Merit Scholarship for Top Rankers in University Merit Lists"),
    ("Advanced Merit Scholarship for Outstanding", "Advanced Merit Scholarship for Outstanding Performers in A-Levels"),
    ("Exemption of Admission Fee to Bahria", "Admission Fee Exemption for Bahria Graduates/Alumni (MBA/MS/MPhil/PhD)"),
    ("Incentives to attract High Achieving", "Incentives to Attract High Achieving Candidates into PG Programs"),
    ("General Rules for Award of BU Scholarships", "General Rules for Award of BU Scholarships"),
]


def clean_page(pno, text):
    out = []
    pending = ""
    for line in text.split("\n"):
        s = line.replace("\uf095", "- ")
        s = re.sub(r"\s+", " ", s).strip()
        if not s or s.isdigit():
            continue
        if any(h in s for h in HEADER_WORDS):
            continue
        if s == "•":
            pending = "- "
            continue
        if re.fullmatch(r"(i|ii|iii|iv|v)\.", s):
            pending = s + " "
            continue
        if pending:
            s = pending + s
            pending = ""
        out.append(s)

    # "1st Position Holder" + agli line (percentage) jodna
    merged = []
    i = 0
    while i < len(out):
        if out[i].endswith("Holder") and i + 1 < len(out):
            merged.append(out[i] + " " + out[i + 1])
            i += 2
        else:
            merged.append(out[i])
            i += 1
    out = merged

    def norm(x):
        return re.sub(r"[^a-z]", "", x.lower())

    tail = TAIL_DROP.get(pno)
    if tail and [norm(x) for x in out[-len(tail):]] == [norm(x) for x in tail]:
        out = out[:-len(tail)]
    elif out and norm(out[-1]) in [norm(x) for x in GENERIC_TAIL]:
        out = out[:-1]

    if pno == 53 and out[:3] == ["Bahria University", "Psychological", "Services Centres"]:
        out = [" ".join(out[:3])] + out[3:]
    return out


def join_hyphen(items):
    # items: [(page, line)]; line "-" par khatam ho to agli line se jodo
    out = []
    i = 0
    while i < len(items):
        p, l = items[i]
        while l.endswith("-") and len(l) > 1 and l[-2].isalpha() and i + 1 < len(items):
            i += 1
            l = l[:-1] + items[i][1]
        out.append((p, l))
        i += 1
    return out


def split_big(text):
    if len(text) <= MAX_CHARS:
        return [text]
    parts = []
    start = 0
    while start < len(text):
        end = min(start + MAX_CHARS, len(text))
        if end < len(text):
            cut = text.rfind("\n", start + MAX_CHARS - 500, end)
            if cut != -1:
                end = cut
        parts.append(text[start:end].strip())
        if end >= len(text):
            break
        start = end - OVERLAP
    return parts


def detect_heading(stream, i):
    line = stream[i][1]
    for prefix, title in SUB_HEADINGS:
        if line.startswith(prefix):
            return title
    m = re.match(r"^([2-9])\. (.+)", line)
    if m:
        rest = m.group(2)
        if ";" in rest:
            rest = rest.split(";")[0]
        elif rest.count("(") > rest.count(")") and i + 1 < len(stream):
            rest = rest + " " + stream[i + 1][1]
        return rest.strip(" .")
    return None


with open(PAGES_PATH, encoding="utf-8") as f:
    pages = json.load(f)
by_page = {p["page"]: p["text"] for p in pages if p["doc"] == DOC}

raw_chunks = []  # (page, title, text)

# 1) narrative pages: same title wale lagatar pages aik chunk
groups = {}
for pno in sorted(PAGE_TITLES):
    title = PAGE_TITLES[pno]
    lines = [(pno, l) for l in clean_page(pno, by_page[pno])]
    if title not in groups:
        groups[title] = {"page": pno, "items": []}
    groups[title]["items"] += lines
for title, g in groups.items():
    items = join_hyphen(g["items"])
    lines_out = [l for _, l in items]
    if title == "Business Incubation Centre" and len(lines_out[-1]) < 20 and len(lines_out[-2]) < 20:
        lines_out = lines_out[:-2]  # aakhri 2 lines: Networking / Pertners
    raw_chunks.append((g["page"], title, "\n".join(lines_out)))

# 2) scholarship pages 30-35: aik lambi stream, phir headings par section
stream = []
for pno in SCHOLAR_PAGES:
    lines = clean_page(pno, by_page[pno])
    if pno == 33:
        idx = [i for i, l in enumerate(lines) if l.startswith("Merit in Annual Exam")]
        if idx:
            blocks = []
            for k, i in enumerate(idx):
                j = idx[k + 1] if k + 1 < len(idx) else len(lines)
                blocks.append(" ".join(lines[i:j]))
            body = lines[:idx[0]]
            lines = []
            for l in body:
                lines.append(l)
                for n, label in enumerate(TABLE_LABELS):
                    if l == label and n < len(blocks):
                        lines.append(blocks[n])
    stream += [(pno, l) for l in lines]
stream = join_hyphen(stream)

sections = []
for i, (pno, line) in enumerate(stream):
    t = detect_heading(stream, i)
    if t:
        sections.append({"title": "Scholarships: " + t, "page": pno, "lines": []})
    if not sections:
        print("WARNING: heading se pehle ki line:", line)
        sections.append({"title": "Scholarships: (no heading)", "page": pno, "lines": []})
    sections[-1]["lines"].append(line)
for s in sections:
    raw_chunks.append((s["page"], s["title"], "\n".join(s["lines"])))

# 3) size rule + metadata
with open(CHUNKS_PATH, encoding="utf-8") as f:
    old = json.load(f)
keep = [c for c in old if c.get("doc_name") != DOC]
id_is_int = isinstance(keep[0]["chunk_id"], int)
next_id = max(int(c["chunk_id"]) for c in keep) + 1

raw_chunks.sort(key=lambda x: x[0])
final = []
for page, title, text in raw_chunks:
    for part in split_big(text):
        if len(part) < MIN_CHARS:
            continue
        cid = next_id + len(final)
        final.append({
            "doc_name": DOC,
            "page": page,
            "section_title": title,
            "chunk_id": cid if id_is_int else str(cid),
            "text": part,
        })

# 4) test output
sample = [c for c in old if c.get("doc_name") == "drug_handbook_2026"]
print("SAMPLE KEYS:", list(sample[0].keys()), "| id:", sample[0].get("chunk_id"))
if set(sample[0].keys()) != set(final[0].keys()):
    print("KEY MISMATCH: purane chunks ki keys alag hain. Ruk jao, yeh line Claude ko bhejo.")
    sys.exit()

print("New chunks:", len(final))
for c in final:
    print(c["chunk_id"], "| p", c["page"], "|", len(c["text"]), "|", c["section_title"])

print("\n--- BUMDC chunk ---")
for c in final:
    if "BUMDC" in c["section_title"]:
        print(c["text"])

bad = [c["chunk_id"] for c in final if any(0xF000 <= ord(ch) <= 0xF8FF for ch in c["text"])]
print("\nSymbol chars bache hain in chunks mein:", bad)

PEEK = []  # final list ki position (1 se shuru), jaise [5, 6, 13]
for k in PEEK:
    c = final[k - 1]
    print("\n---", c["chunk_id"], c["section_title"], "---")
    print(c["text"])

print("\n--- TAILS ---")
for c in final:
    print(c["chunk_id"], repr(c["text"][-70:]))

# 5) merge
if MERGE:
    merged = keep + final
    with open(CHUNKS_PATH, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    print("Merged. chunks.json total:", len(merged))
else:
    print("MERGE = False, kuch likha nahi.")