"""Router accuracy test (LLM aur RAG nahi chalte, sirf routing)."""
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "src", "api"))
from actions import try_attendance  # noqa: E402
from leave import is_leave_request  # noqa: E402

TESTS = {
    "attendance": [
        "My attendance is 32/48",
        "I attended 30 out of 45 classes, am I safe?",
        "I have been present in 25 of 40 lectures",
        "45 total classes, attended 36",
        "attendance 18/30 hai, kya short hai?",
        "40 mein se 28 classes li hain",
        "meri 36 classes mein se 30 present hain",
        "میری حاضری 20/32 ہے",
        "48 میں سے 35 کلاسیں لی ہیں",
        "can I miss more classes if I have 27/30?",
    ],
    "leave": [
        "Draft a leave application for my sister's wedding",
        "Please write an application for sick leave",
        "I need a leave letter for 3 days",
        "Can you make a leave request letter to my HOD?",
        "shadi ke liye chutti ki darkhwast likhein",
        "bimari ki chutti ki application bana dein",
        "HOD ke naam leave application likh dein",
        "mujhe ek din ki leave application chahiye",
        "بیماری کی چھٹی کی درخواست لکھیں",
        "مجھے چھٹی کی درخواست چاہیے",
    ],
    "policy": [
        "What is the late fee?",
        "What is the minimum attendance required?",
        "What happens if my attendance is below 75%?",
        "Can I write the exam if I was on medical leave?",
        "How do I submit a leave application?",
        "attendance ki shart kya hai?",
        "semester freeze karne ka tareeqa kya hai?",
        "plagiarism ki saza kya hai?",
        "چھٹی کے اصول کیا ہیں؟",
        "داخلے کی اہلیت کیا ہے؟",
    ],
}


def route(question):
    """main.py wali hi tarteeb: leave -> attendance -> policy."""
    if is_leave_request(question):
        return "leave"
    if try_attendance(question, "English") is not None:
        return "attendance"
    return "policy"


total = correct = 0
for expected, questions in TESTS.items():
    ok = 0
    for q in questions:
        got = route(q)
        ok += got == expected
        if got != expected:
            print(f"FAIL expected={expected} got={got} | {q}")
    print(f"{expected}: {ok}/{len(questions)}")
    total += len(questions)
    correct += ok
print(f"Routing accuracy: {correct}/{total} ({100 * correct / total:.1f}%)")