"""
Actions (router ke kaam): Step 1 = attendance calculator.

Yeh file src/api/ mein rakho (main.py ke saath): src/api/actions.py
Isme koi LLM, network ya model nahi chahiye. Sirf hisab, is liye jawab hamesha sahi hota hai.

Logic:
  1. Sawal mein attendance ke lafz hon (attend, hazri, class...) aur do number hon
     (jaise 40/50, "40 out of 50", "50 mein se 40") to yeh calculator ka sawal hai.
  2. Percentage = attended / total * 100. Kam az kam 75% chahiye [handbook_spring_2026, p32].
  3. Agar 75% ya zyada: kitni aur classes miss kar sakte hain?
        attended / (total + n) >= 0.75   =>   n = floor((4*attended - 3*total) / 3)
  4. Agar 75% se kam: lagatar kitni classes attend karni hongi?
        (attended + n) / (total + n) >= 0.75   =>   n = 3*total - 4*attended
  5. Jawab sawal ki zabaan mein (English / Roman Urdu / Urdu).
"""
import re

REQUIRED = 75
CITE = "[handbook_spring_2026, p32]"

# Urdu (٠١٢) aur Persian (۰۱۲) digits ko 0-9 mein badalne ke liye
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

# Sawal attendance ka hai ya nahi: in mein se koi lafz hona chahiye
_KEYWORDS = ("attend", "hazri", "hazir", "حاضر", "class", "lecture")


def parse_attendance(question):
    """(attended, total) wapas deta hai, ya None agar yeh calculator ka sawal nahi."""
    q = question.translate(_DIGITS).lower()
    if not any(k in q for k in _KEYWORDS):
        return None

    # "50 mein se 40" / "50 me se 40" / "50 میں سے 40": pehla number total hai
    m = re.search(r"(\d+)\s*(?:mein se|me se|میں سے)\s*(\d+)", q)
    if m:
        total, attended = int(m.group(1)), int(m.group(2))
    else:
        # "40/50" ya "40 out of 50" ya "40 of 50": pehla number attended hai
        m = re.search(r"(\d+)\s*(?:/|out of|of)\s*(\d+)", q)
        if m:
            attended, total = int(m.group(1)), int(m.group(2))
        else:
            # "attended 40 total 50": do number aur 'total' ka lafz
            nums = re.findall(r"\d+", q)
            if len(nums) != 2 or not any(w in q for w in ("total", "kul", "کل")):
                return None
            attended, total = min(map(int, nums)), max(map(int, nums))

    if total <= 0 or attended > total:
        return None
    return attended, total


def attendance_reply(attended, total, language="English"):
    """Hisab karke jawab ka text banata hai (jawab ki zabaan: language)."""
    pct = 100 * attended / total
    if 4 * attended >= 3 * total:          # pct >= 75
        low = False
        n = (4 * attended - 3 * total) // 3
    else:
        low = True
        n = 3 * total - 4 * attended

    if language == "Urdu":
        text = f"آپ کی حاضری {pct:.1f}% ہے (کل {total} میں سے {attended} کلاسیں)۔ کم از کم {REQUIRED}% درکار ہے {CITE}۔"
        if low:
            text += f" آپ کی حاضری {REQUIRED}% سے کم ہے۔ {REQUIRED}% تک پہنچنے کے لیے آپ کو اگلی {n} کلاسیں مسلسل لگانی ہوں گی۔"
        elif n > 0:
            text += f" آپ مزید {n} کلاسیں چھوڑ سکتے ہیں، پھر بھی حاضری {REQUIRED}% سے کم نہیں ہوگی۔"
        else:
            text += f" اب کوئی اور کلاس چھوڑنے سے حاضری {REQUIRED}% سے کم ہو جائے گی۔"
    elif language == "Roman Urdu":
        text = f"Aap ki attendance {pct:.1f}% hai ({total} mein se {attended} classes). Kam az kam {REQUIRED}% zaroori hai {CITE}."
        if low:
            text += f" Aap ki attendance {REQUIRED}% se kam hai. {REQUIRED}% tak pohanchne ke liye aap ko agli {n} classes lagatar attend karni hongi."
        elif n > 0:
            text += f" Aap mazeed {n} classes miss kar sakte hain, phir bhi attendance {REQUIRED}% se kam nahi hogi."
        else:
            text += f" Ab koi aur class miss karne se attendance {REQUIRED}% se kam ho jaye gi."
    else:
        text = f"Your attendance is {pct:.1f}% ({attended} of {total} classes). The minimum required is {REQUIRED}% {CITE}."
        if low:
            text += f" You are below {REQUIRED}%. You must attend the next {n} classes in a row to reach {REQUIRED}%."
        elif n > 0:
            text += f" You can miss {n} more {'class' if n == 1 else 'classes'} and stay at {REQUIRED}% or above."
        else:
            text += f" You cannot miss any more classes without falling below {REQUIRED}%."
    return text


def try_attendance(question, language="English"):
    """Calculator ka sawal ho to jawab (str), warna None (phir router doosra raasta chunega)."""
    parsed = parse_attendance(question)
    if parsed is None:
        return None
    return attendance_reply(parsed[0], parsed[1], language)


if __name__ == "__main__":
    # Test: python src\api\actions.py
    tests = [
        ("attendance 40/50", "English"),
        ("I attended 30 out of 50 classes, what now?", "English"),
        ("50 mein se 40 classes attend hain", "Roman Urdu"),
        ("میری حاضری 45/50 ہے", "Urdu"),
        ("attendance 50/50", "English"),
        ("attended 3 total 4 classes", "English"),
        ("What is the minimum attendance required?", "English"),   # None hona chahiye
        ("40/50", "English"),                                       # None (attendance ka lafz nahi)
        ("75 percent of 3 classes?", "English"),                    # None
    ]
    for q, lang in tests:
        print(f"\nSawal: {q}  [{lang}]")
        print("Jawab:", try_attendance(q, lang))