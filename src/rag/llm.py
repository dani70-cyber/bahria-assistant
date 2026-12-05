import os
import re
import sys
import time

import requests
from dotenv import load_dotenv

load_dotenv()

GEMINI_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
NVIDIA_KEY = os.getenv("NVIDIA_API_KEY")
GROQ_KEY = os.getenv("GROQ_API_KEY")

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
NVIDIA_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
OLLAMA_URL = "http://localhost:11434/v1/chat/completions"   # local open-source model (Ollama)

# ---------------------------------------------------------------------------
# FALLBACK CHAIN: upar se neeche, pehla chalne wala jawab deta hai.
# Free-tier limits (dono console ke Rate Limit page se):
#   gemini-3.5-flash-lite : 15 req/min, 500 req/din, 250K tok/min -> roz ka workhorse
#   gemini-4-hydrogen     :  5 req/min,  20 req/din                -> sab se achha, demo ke liye bachao
#   gemini-3.8-flash      :  5 req/min,  20 req/din
#   Groq (har model alag): 30 req/min, 1000 req/din, magar sirf 8K tok/min aur 200K tok/din
#                          -> emergency backup (is liye Groq ko chhota prompt jata hai, short_msg)
# Demo ke din Hydrogen ki line sab se upar kar do.
# NVIDIA aur local (Ollama) abhi band hain: chalu karne ke liye # hata do.
# Naam check karne ke liye:  python src\rag\llm.py models groq
# ---------------------------------------------------------------------------
CHAIN = [
    ("gemini", "gemini-3.5-flash-lite"),
    ("gemini", "gemini-4-hydrogen"),
    ("gemini", "gemini-3.8-flash"),
    ("groq", "openai/gpt-oss-120b"),
    ("groq", "qwen/qwen3.8-27b"),
    ("groq", "openai/gpt-oss-20b"),
    # ("nvidia", "nvidia/llama-3.3-nemotron-super-49b-v1.5"),
    # ("nvidia", "meta/llama-3.3-70b-instruct"),
    # ("ollama", "qwen3:4b"),   # local: pehle ollama install + model pull, naam ollama.com/library se
]

# Per-minute limit se bachne ke liye: is model ki do requests ke beech kam az kam itne seconds
MIN_GAP = {"gemini-3.5-flash-lite": 4.5}   # 15 req/min = har 4 sec mein 1

RETRIES = 2          # 503/500/minute-limit par itni dafa dobara
TIMEOUT = 60         # seconds
TIMEOUTS = {"ollama": 300}   # local CPU par jawab dair se aata hai
BLOCK_DAILY = 3600   # roz ki limit khatam: aik ghanta is model ko chhor do
BLOCK_BAD = 3600     # galat model naam / galat key: aik ghanta chhor do
BLOCK_SHORT = 90     # timeout / baar baar fail: thori der chhor do

# (provider, model) -> time.time() tak band
_blocked = {}
_last_call = {}


def _pace(item):
    """Agar is model ko abhi abhi call kiya tha to MIN_GAP poora hone tak ruko."""
    gap = MIN_GAP.get(item[1], 0)
    wait = _last_call.get(item, 0) + gap - time.time()
    if wait > 0:
        time.sleep(wait)
    _last_call[item] = time.time()


def _key_for(provider):
    return {"gemini": GEMINI_KEY, "nvidia": NVIDIA_KEY, "groq": GROQ_KEY, "ollama": "local"}[provider]


def _is_blocked(item):
    return _blocked.get(item, 0) > time.time()


def _block(item, seconds):
    _blocked[item] = time.time() + seconds


def _clean(text):
    """Kuch reasoning models <think>...</think> likhte hain, usay hata do."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    return text.strip()


def _call_once(provider, model, system_prompt, user_msg):
    """Aik request. (text, error, block_seconds) wapas deta hai.
    text khali ho aur block_seconds 0 ho to transient error (retry ho sakta hai)."""
    tag = f"{provider}/{model}"
    t = TIMEOUTS.get(provider, TIMEOUT)
    try:
        if provider == "gemini":
            resp = requests.post(
                GEMINI_URL.format(model),
                headers={"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"},
                json={
                    "system_instruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": user_msg}]}],
                    "generationConfig": {"temperature": 0.2},
                },
                timeout=t,
            )
        else:
            url = {"nvidia": NVIDIA_URL, "groq": GROQ_URL, "ollama": OLLAMA_URL}[provider]
            resp = requests.post(
                url,
                headers={"Authorization": "Bearer " + _key_for(provider), "Content-Type": "application/json"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_msg},
                    ],
                    "temperature": 0.2,
                    "max_tokens": 900 if provider in ("groq", "nvidia") else 1500,
                },
                timeout=t,
            )
    except requests.Timeout:
        return "", f"{tag} timeout", BLOCK_SHORT
    except requests.RequestException as e:
        return "", f"{tag} network error: {str(e)[:100]}", BLOCK_SHORT

    if resp.status_code == 200:
        try:
            data = resp.json()
            if provider == "gemini":
                parts = data["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts)
            else:
                text = data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, ValueError):
            text = ""
        text = _clean(text)
        if text:
            return text, "", 0
        return "", f"{tag} khali jawab", BLOCK_SHORT

    body = resp.text[:300]
    err = f"{tag} error {resp.status_code}: {body}"
    squashed = body.lower().replace(" ", "").replace("_", "")

    if resp.status_code == 429:
        if "perday" in squashed:
            return "", err, BLOCK_DAILY      # roz ki limit khatam
        return "", err, 0                    # per-minute limit: thora ruk kar retry
    if resp.status_code == 413:
        return "", err, BLOCK_SHORT          # prompt is model ke liye bohat bara
    if resp.status_code in (400, 401, 403, 404, 422):
        return "", err, BLOCK_BAD            # naam ya key galat: retry bekar
    return "", err, 0                        # 500/503 wagera: retry


def generate(system_prompt, user_msg, short_msg=None, chain=None):
    """Chain mein se pehle chalne wale model se jawab leta hai.
    short_msg: chhota prompt, Groq/local ke liye (unki token limit kam hai).
    (text, used) wapas deta hai, jaise ('...', 'groq/openai/gpt-oss-120b')."""
    errors = []
    for provider, model in (chain or CHAIN):
        item = (provider, model)
        if not _key_for(provider):
            continue                          # is provider ki key .env mein nahi
        if _is_blocked(item):
            continue                          # pehle fail ho chuka, abhi skip

        for attempt in range(RETRIES):
            _pace(item)
            msg = short_msg if (short_msg and provider in ("groq", "ollama")) else user_msg
            text, err, block = _call_once(provider, model, system_prompt, msg)
            if text:
                return text, f"{provider}/{model}"
            errors.append(err)
            if block:
                _block(item, block)
                break
            time.sleep(2 * (attempt + 1))
        else:
            _block(item, BLOCK_SHORT)         # retries khatam, thori der chhor do

    short = " | ".join(e[:160] for e in errors[-6:]) or "koi provider key nahi mili (.env check karo)"
    return "LLM error: sab models fail. " + short, "none"


def _test_chain():
    """Har model ko aik chhota test bhejta hai, taake naam aur keys verify ho jayen."""
    for provider, model in CHAIN:
        if not _key_for(provider):
            print(f"  SKIP  {provider}/{model}  (.env mein key nahi)")
            continue
        text, err, _ = _call_once(provider, model, "Reply in one word.", "Say OK")
        if text:
            print(f"  OK    {provider}/{model}  -> {text[:40]!r}")
        else:
            print(f"  FAIL  {err[:200]}")


def _list_models(provider, needle=""):
    url = {"nvidia": "https://integrate.api.nvidia.com/v1/models", "groq": "https://api.groq.com/openai/v1/models"}[provider]
    resp = requests.get(url, headers={"Authorization": "Bearer " + _key_for(provider)}, timeout=30)
    if resp.status_code != 200:
        print("Error", resp.status_code, resp.text[:200])
        return
    ids = sorted(m["id"] for m in resp.json()["data"])
    ids = [i for i in ids if needle.lower() in i.lower()]
    print(f"{provider}: {len(ids)} models")
    for i in ids:
        print("  ", i)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "models":
        _list_models(args[1] if len(args) > 1 else "nvidia", args[2] if len(args) > 2 else "")
    else:
        print("Chain test:")
        _test_chain()