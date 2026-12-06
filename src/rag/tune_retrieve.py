import retrieve as R

# sawal -> sahi chunk ids (jo asli output mein dekhe)
GOLD = {
    "attendance policy": {"375"},
    "attendance ki shart kya hai?": {"375"},
    "late fee kitni hai?": {"358", "246"},
    "plagiarism ki saza kya hai?": {"745"},
    "GPA kaise calculate hota hai?": {"266", "30", "26"},
    "probation kya hota hai?": {"278"},
}

# (BM25_WEIGHT, BM25_POOL); weight 0 = BM25 band = purana dense
CONFIGS = [(0, 10), (0.25, 10), (0.5, 10), (1.0, 10), (1.0, 20)]

names = list(GOLD)
for i, q in enumerate(names, 1):
    print(f"Q{i} = {q}")
print("\nHar Q ke neeche: sahi chunk top-5 mein kis number par (- = nahi aaya)\n")
print(f"{'WEIGHT':>6} {'POOL':>4} | HITS | " + " ".join(f"Q{i}" for i in range(1, len(names) + 1)))

for w, pool in CONFIGS:
    R.BM25_WEIGHT = w
    R.BM25_POOL = pool
    ranks = []
    for q in names:
        ids = [r["chunk_id"] for r in R.retrieve(q, k=5)]
        pos = [i + 1 for i, c in enumerate(ids) if c in GOLD[q]]
        ranks.append(pos[0] if pos else None)
    hits = sum(1 for r in ranks if r)
    row = " ".join(f"{(r if r else '-'):>2}" for r in ranks)
    print(f"{w:>6} {pool:>4} | {hits:>2}/{len(names)} | {row}")