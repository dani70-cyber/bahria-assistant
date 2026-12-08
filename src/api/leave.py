"""Leave application draft action.
try_leave() draft banata hai. Agar sawal draft ki request nahi to None (RAG chalega)."""
import re

# Teeno cheezen honi chahiyen: leave ka lafz + application ka lafz + likhne ki request
LEAVE = re.compile(r"\bleave\b|\bch+ut+(i|ti|tti|iyan|tiyan)\b|\brukhsat\b|چھٹی|چھٹیوں|رخصت", re.I)
DOC = re.compile(r"\bapplication\b|\bletter\b|\bdarkh?[wa]*a?st\b|درخواست|ایپلیکیشن", re.I)
ASK = re.compile(
    r"\b(write|draft|compose|generate|create|prepare|make)\b|\bi need\b|\bi want\b"
    r"|\blikh(o|do|\s?d\w+|\s?kar)?\b|\blikhein\b|\bbana(o|do|ye|yein|\s?d\w+|\s?kar)?\b"
    r"|(application|darkhwast)\s+chahiye"
    r"|لکھ\s?(دیں|دو|دیجیے|کر)|لکھیں|لکھو|بنا\s?(دیں|دو|کر)|بنائیں|بناؤ|درخواست\s+چاہیے",
    re.I,
)

LANG = {
    "English": "Write in English.",
    "Roman Urdu": "Write in formal Roman Urdu using ONLY English (Latin) letters. Never use Urdu or Hindi script.",
    "Urdu": "Write in formal Urdu using Urdu script.",
}


def is_leave_request(question):
    return bool(LEAVE.search(question) and DOC.search(question) and ASK.search(question))


# detect_language chhote jumlay ("chutti ki application likh do") ko English samajh leta hai
ROMAN = re.compile(r"\bch+ut+\w*|\blikh\w*|\bbana\w*|\bchahiye\b|\bdarkh\w*", re.I)


def leave_prompt(language):
    return (
        "You write formal leave applications for Bahria University students. "
        "Output only the application: recipient, subject, salutation, short body, closing. "
        "Use only the details the student gave. For anything missing write a placeholder "
        "such as [Your Name], [Enrollment No], [Start Date], [Reason]. "
        "Never invent reasons, dates, names or university rules. "
        "Do not add any fact the student did not state: no doctor advice, medical certificate or severity. "
        "If the student gave the number of days, write that number, not a placeholder. "
        "Address it to The Head of Department unless the student names someone else. "
        "Keep it under 150 words. Plain text only, no markdown. "
        + LANG[language]
    )


def try_leave(question, language, generate):
    """(text, model, language) ya None."""
    if not is_leave_request(question):
        return None
    if language == "English" and ROMAN.search(question):
        language = "Roman Urdu"
    text, used = generate(leave_prompt(language), question, question)
    return text, used, language


if __name__ == "__main__":
    import os
    import sys

    sys.path.append(os.path.join(os.path.dirname(__file__), "..", "rag"))
    from llm import generate

    tests = [
        ("Write a leave application for 2 days due to fever", True),
        ("chutti ki application likh do", True),
        ("mujhe 3 din ki chutti ki application chahiye", True),
        ("چھٹی کی درخواست لکھ دیں", True),
        ("What is the leave policy?", False),
        ("How to apply for semester leave?", False),
        ("leave application ke liye kya documents chahiye?", False),
        ("attendance 40/50", False),
    ]
    ok = 0
    for q, expected in tests:
        got = is_leave_request(q)
        ok += got == expected
        print("OK  " if got == expected else "FAIL", got, "|", q)
    print(f"{ok}/{len(tests)} sahi\n")

    text, used, _ = try_leave(tests[0][0], "English", generate)
    print("Model:", used)
    print(text)