"""
BUAI - Discord bot

Discord se sawal leta hai -> FastAPI /ask ko bhejta hai -> jawab + citations wapas bhejta hai.
Kaam karta hai: DM mein (seedha sawal), aur server mein (bot ko @mention karke).
Pehle server chalao (terminal 1), phir yeh bot (terminal 2).

Run (project root se, (venv) active):
    python src\\bot\\discord_bot.py
"""

import asyncio
import os
import re
import sys

import discord
import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_BOT_TOKEN")
ASK_API_URL = os.getenv("ASK_API_URL", "http://127.0.0.1:8000/ask")

if not TOKEN:
    print("DISCORD_BOT_TOKEN .env mein nahi mila. .env mein likho: DISCORD_BOT_TOKEN=...")
    sys.exit(1)

MAX_LEN = 1900  # Discord ki limit 2000 characters hai

DOC_NAMES = {
    "handbook_spring_2026": "Student Handbook",
    "admission_policy": "Admission Policy",
    "anti_plagiarism_2023": "Anti-Plagiarism",
    "drug_handbook_2026": "Drug Policy",
    "prospectus_2026": "Prospectus 2026",
}

WELCOME = (
    "Assalam o Alaikum! Main **BUAI**, Bahria University Smart Assistant hoon.\n"
    "Main official documents (Handbook, Admission Policy, Prospectus, Anti-Plagiarism, "
    "Drug Policy) se citation ke saath jawab deta hoon.\n\n"
    "English, Roman Urdu ya Urdu mein sawal likho. Misal:\n"
    "- What is the late fee?\n"
    "- attendance ki shart kya hai?\n"
    "- plagiarism ki saza kya hai?\n\n"
    "Server mein mujhe @mention karo, DM mein seedha sawal bhejo."
)

intents = discord.Intents.default()
intents.message_content = True  # Developer Portal mein bhi MESSAGE CONTENT INTENT on karna zaroori hai
client = discord.Client(intents=intents)


def ask_api(question):
    """Blocking call (thread mein chalegi). (jawab_text, error_text) wapas deta hai."""
    try:
        r = requests.post(ASK_API_URL, json={"question": question, "k": 5}, timeout=150)
    except requests.ConnectionError:
        return None, "Server abhi band hai. Thori der baad dobara koshish karo."
    except requests.Timeout:
        return None, "Jawab mein bohat der lag gayi. Dobara koshish karo."
    except Exception as e:
        print(f"[bot] ask error: {e}")
        return None, "Kuch ghalat ho gaya. Dobara koshish karo."

    if r.status_code == 422:
        return None, "Sawal bohat chhota ya bohat lamba hai (2 se 500 characters ke beech likho)."
    if r.status_code != 200:
        print(f"[bot] /ask status {r.status_code}: {r.text[:200]}")
        return None, "Server se masla aaya. Thori der baad dobara koshish karo."

    data = r.json()
    text = (data.get("answer") or "").strip()
    # Citations jawab ke andar hi hain: [doc_name, p12] -> (Student Handbook, p.12)
    text = re.sub(
        r"\[([a-z0-9_]+),\s*p(\d+)\]",
        lambda m: f"({DOC_NAMES.get(m.group(1), m.group(1))}, p.{m.group(2)})",
        text,
        flags=re.I,
    )
    return (text or "Jawab khali aaya. Dobara koshish karo."), None


async def send_long(message, text):
    for i in range(0, len(text), MAX_LEN):
        await message.reply(
            text[i:i + MAX_LEN],
            mention_author=False,
            allowed_mentions=discord.AllowedMentions.none(),
        )


@client.event
async def on_ready():
    print(f"Bot chal raha hai: {client.user}  (band karne ke liye Ctrl + C)")


@client.event
async def on_message(message):
    if message.author.bot:
        return

    is_dm = message.guild is None
    mentioned = client.user in message.mentions
    if not (is_dm or mentioned):
        return

    # @mention hata kar sirf sawal rakho
    question = message.content
    for m in message.mentions:
        question = question.replace(f"<@{m.id}>", "").replace(f"<@!{m.id}>", "")
    question = question.strip()

    if not question or question.lower() in ("help", "/help", "start", "/start", "hi", "hello"):
        await send_long(message, WELCOME)
        return

    print(f"[bot] {message.author}: {question[:80]}")
    async with message.channel.typing():  # jawab banne tak "typing..." dikhata hai
        text, err = await asyncio.to_thread(ask_api, question)
    await send_long(message, err or text)


client.run(TOKEN)