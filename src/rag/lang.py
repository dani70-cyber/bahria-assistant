import re

URDU_SCRIPT = re.compile(r"[\u0600-\u06FF]")

# Roman Urdu ke woh lafz jo English mein nahi hote (is, to, me, main jaise mushtarak lafz jaan kar nahi rakhe)
ROMAN_URDU_WORDS = {
    "hai", "hain", "tha", "thi", "thay", "kya", "kyun", "kyu", "kyon",
    "kaise", "kaisa", "kaisi", "kab", "kaun", "kon", "kahan", "kidhar",
    "kitna", "kitni", "kitne", "kis", "kiska", "kiski",
    "mein", "mei", "nahi", "nahin", "ko", "ka", "ki", "ke",
    "aur", "ya", "agar", "toh", "bhi", "hoon", "hoga", "hogi", "hota", "hoti", "hotay",
    "karna", "karne", "karein", "kare", "sakta", "sakti", "sakte",
    "chahiye", "chahie", "liye", "lye", "wala", "wali", "wale",
    "milta", "milti", "milte", "batao", "batain", "bataye", "bataiye",
    "mujhe", "mera", "meri", "mere", "hamara", "hamari", "apna", "apni",
    "jawab", "shart", "saza", "kuch", "sab", "abhi", "phir", "lekin", "magar",
}


def detect_language(question):
    """'English', 'Roman Urdu' ya 'Urdu' (Urdu script) wapas deta hai."""
    if URDU_SCRIPT.search(question):
        return "Urdu"
    tokens = re.findall(r"[a-z']+", question.lower())
    if not tokens:
        return "English"
    hits = sum(1 for t in tokens if t in ROMAN_URDU_WORDS)
    if hits >= 2 or hits / len(tokens) >= 0.25:
        return "Roman Urdu"
    return "English"


if __name__ == "__main__":
    tests = [
        ("attendance policy?", "English"),
        ("What is the late fee?", "English"),
        ("What is the Financial Assistance Scholarship?", "English"),
        ("can I freeze my semester", "English"),
        ("Tell me about the plagiarism penalties", "English"),
        ("late fee kitni hai?", "Roman Urdu"),
        ("plagiarism ki saza kya hai?", "Roman Urdu"),
        ("BUMDC mein MBBS ke first position ko kitna scholarship milta hai?", "Roman Urdu"),
        ("kya main semester freeze kar sakta hoon?", "Roman Urdu"),
        ("fee kitni?", "Roman Urdu"),
        ("mujhe grade B ke liye kitne marks chahiye", "Roman Urdu"),
        ("اٹینڈنس کی شرط کیا ہے؟", "Urdu"),
    ]
    ok = 0
    for q, expected in tests:
        got = detect_language(q)
        mark = "OK  " if got == expected else "FAIL"
        ok += got == expected
        print(f"{mark} {got:11} (expected {expected:11}) | {q}")
    print(f"\n{ok}/{len(tests)} sahi")