import networkx as nx

from kg_data import SUBJECT_KEYWORDS, TRIPLES
from urdu_keywords import URDU_KEYWORDS

for _s, _w in URDU_KEYWORDS.items():
    if _s in SUBJECT_KEYWORDS:
        SUBJECT_KEYWORDS[_s] = SUBJECT_KEYWORDS[_s] + _w

def build_graph():
    """Triples se MultiDiGraph: subject --relation--> object (edge par doc, page)."""
    G = nx.MultiDiGraph()
    for subject, relation, obj, doc, page in TRIPLES:
        G.add_edge(subject, obj, relation=relation, doc=doc, page=page)
    return G


G = build_graph()


def query_kg(question, top=2):
    """Sawal mein keywords dhoondta hai, top matching subjects ke facts wapas deta hai."""
    q = question.lower()

    scores = {}
    for subject, keywords in SUBJECT_KEYWORDS.items():
        hits = [k for k in keywords if k in q]
        if hits:
            # lamba keyword zyada khaas hai, is liye score mein lambai bhi jodi
            scores[subject] = sum(len(k) for k in hits)

    ranked = sorted(scores, key=scores.get, reverse=True)[:top]

    facts = []
    for subject in ranked:
        for _, obj, data in G.out_edges(subject, data=True):
            facts.append(
                {
                    "subject": subject,
                    "relation": data["relation"],
                    "object": obj,
                    "doc": data["doc"],
                    "page": data["page"],
                }
            )
    return facts


def facts_to_text(facts):
    """LLM ke prompt ke liye facts ko text mein badalta hai."""
    lines = []
    for f in facts:
        lines.append(f"{f['subject']} | {f['relation']}: {f['object']} [{f['doc']}, p{f['page']}]")
    return "\n".join(lines)


if __name__ == "__main__":
    print("Nodes:", G.number_of_nodes(), "| Edges:", G.number_of_edges())
    tests = [
        "attendance ki shart kya hai?",
        "late fee kitni hai?",
        "plagiarism ki saza kya hai?",
        "BUMDC MBBS first position scholarship",
        "grade B ka matlab kya hai?",
        "kya main semester freeze kar sakta hoon?",
        "aaj ka mausam kaisa hai?",
    ]
    for q in tests:
        facts = query_kg(q)
        print("\nSawal:", q, "| facts:", len(facts))
        for f in facts[:4]:
            print("  ", f["subject"], "|", f["relation"], "|", f["object"][:60], f"[p{f['page']}]")