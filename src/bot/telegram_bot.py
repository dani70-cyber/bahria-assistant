"""
BUAI - Telegram bot (long polling)

Telegram se sawal leta hai -> FastAPI /ask ko bhejta hai -> jawab + citations wapas bhejta hai.
Pehle server chalao (terminal 1), phir yeh bot (terminal 2).

Run (project root se, (venv) active):
    python src\\bot\\telegram_bot.py
"""

import os
import sys
import time
import threading

import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ASK_API_URL = os.getenv("ASK_API_URL", "http://127.0.0.1:8000/ask")

if not TOKEN:
    print("TELEGRAM_BOT_TOKEN .env mein nahi mila. .env mein likho: TELEGRAM_BOT_TOKEN=...")
    sys.exit(1)

TG = f"https://api.telegram.org/bot{TOKEN}"
MAX_LEN = 4000  # Telegram ki limit 4096 hai

WELCOME = (
    "Assalam o Alaikum! Main Bahria University Smart Assistant hoon.\n\n"
    "Main Bahria ke official documents (Handbook, Admission Policy, Prospectus, "
    "Anti-Plagiarism, Drug Policy) se aap ke sawalon ka jawab deta hoon, citation ke saath.\n\n"
    "English, Roman Urdu ya Urdu mein sawal likho. Misal:\n"
    "- What is the late fee?\n"
    "- attendance ki shart kya hai?\n"
    "- plagiarism ki saza kya hai?"
)

HELP = (
    "Bas apna sawal text mein likho, main jawab dunga.\n\n"
    "/start - welcome message\n"
    "/help - yeh madad\n\n"
    "Note: jawab sirf official documents par mabni hota hai. "
    "Zaroori maamle mein university office se confirm zaroor karo."
)


def tg_send(chat_id, text):
    """Message bhejo; lamba ho to tukron mein."""
    for i in range(0, len(text), MAX_LEN):
        part = text[i:i + MAX_LEN]
        try:
            requests.post(
                f"{TG}/sendMessage",
                json={"chat_id": chat_id, "text": part},
                timeout=20,
            )
        except requests.RequestException as e:
            print(f"[bot] sendMessage fail: {e}")


def typing_loop(chat_id, stop_event):
    """Jab tak jawab ban raha hai, 'typing...' dikhao (har 4 sec)."""
    while not stop_event.is_set():
        try:
            requests.post(
                f"{TG}/sendChatAction",
                json={"chat_id": chat_id, "action": "typing"},
                timeout=10,
            )
        except requests.RequestException:
            pass
        stop_event.wait(4)


def format_reply(data):
    """/ask ke JSON se Telegram ka text banao."""
    answer = (data.get("answer") or "").strip()
    sources = data.get("sources") or []
    if sources:
        lines = []
        for s in sources:
            doc = s.get("doc_name", "?")
            page = s.get("page", "?")
            lines.append(f"- {doc}, p.{page}")
        answer += "\n\nSources:\n" + "\n".join(lines)
    return answer


def handle_question(chat_id, question):
    stop = threading.Event()
    t = threading.Thread(target=typing_loop, args=(chat_id, stop), daemon=True)
    t.start()
    try:
        r = requests.post(ASK_API_URL, json={"question": question, "k": 5}, timeout=150)
        if r.status_code == 200:
            reply = format_reply(r.json())
            if not reply:
                reply = "Jawab khali aaya. Dobara koshish karo."
        elif r.status_code == 422:
            reply = "Sawal bohat chhota ya bohat lamba hai (2 se 500 characters ke beech likho)."
        else:
            print(f"[bot] /ask status {r.status_code}: {r.text[:200]}")
            reply = "Server se masla aaya. Thori der baad dobara koshish karo."
    except requests.ConnectionError:
        reply = "Server abhi band hai. Thori der baad dobara koshish karo."
    except requests.Timeout:
        reply = "Jawab mein bohat der lag gayi. Dobara koshish karo."
    except Exception as e:
        print(f"[bot] ask error: {e}")
        reply = "Kuch ghalat ho gaya. Dobara koshish karo."
    finally:
        stop.set()
    tg_send(chat_id, reply)


def handle_update(update):
    msg = update.get("message")
    if not msg:
        return
    chat_id = msg["chat"]["id"]
    text = msg.get("text")

    if not text:
        tg_send(chat_id, "Main sirf text sawal samajhta hoon. Apna sawal likh kar bhejo.")
        return

    text = text.strip()
    cmd = text.split()[0].split("@")[0].lower()
    if cmd == "/start":
        tg_send(chat_id, WELCOME)
    elif cmd == "/help":
        tg_send(chat_id, HELP)
    elif text.startswith("/"):
        tg_send(chat_id, "Yeh command mujhe nahi aati. /help dekho.")
    else:
        who = msg.get("from", {}).get("username") or chat_id
        print(f"[bot] {who}: {text[:80]}")
        handle_question(chat_id, text)


def main():
    try:
        me = requests.get(f"{TG}/getMe", timeout=15).json()
    except requests.RequestException as e:
        print(f"Telegram se rabta nahi hua: {e}")
        sys.exit(1)

    if not me.get("ok"):
        print("Token ghalat lagta hai (getMe fail). .env check karo.")
        sys.exit(1)

    print(f"Bot chal raha hai: @{me['result']['username']}  (band karne ke liye Ctrl + C)")

    offset = None
    while True:
        try:
            params = {"timeout": 30, "allowed_updates": ["message"]}
            if offset is not None:
                params["offset"] = offset
            r = requests.get(f"{TG}/getUpdates", params=params, timeout=45)
            data = r.json()
            if not data.get("ok"):
                print(f"[bot] getUpdates error: {data}")
                time.sleep(5)
                continue
            for update in data["result"]:
                offset = update["update_id"] + 1
                try:
                    handle_update(update)
                except Exception as e:  # aik message ki galti se bot band na ho
                    print(f"[bot] update handle error: {e}")
        except requests.RequestException as e:
            print(f"[bot] network error: {e}")
            time.sleep(5)
        except KeyboardInterrupt:
            print("\nBot band.")
            break


if __name__ == "__main__":
    main()