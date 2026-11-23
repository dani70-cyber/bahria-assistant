# BUAI — Bahria University Smart Assistant
## Complete Project Concept, Progress & Build Guide (Handoff Doc)

**Project Keyword:** `BUAI`  
**Course:** AI Course (BSCS 5) Semester Project  
**Date Created / Updated:** 22 November 2026  
**Primary Developer:** Daniyal (Hardware Mode: code khud likhna hai, AI step-by-step guide karega)  
**Communication Style:** Roman Urdu  
**Environment:** Windows `cmd`, Python 3.12.7, Virtualenv `venv`, Workspace `D:\bahria-assistant`

---

## 1. Project ka Khulasa (Overview)

- **Naam:** Bahria University Smart Assistant (`BUAI`)
- **Kya hai:** AI assistant jo Bahria University ke official documents (*Student Handbook Spring 2026*, *Admission Policy*, *BU Prospectus 2026*) se students ke sawalon ke authentic jawabat deta hai — Urdu, Roman Urdu aur English mein (text aur voice dono formats).
- **Core Architecture:**
  - **RAG:** PyMuPDF (text extraction) + local multilingual embeddings (`paraphrase-multilingual-MiniLM-L12-v2` / `BAAI/bge-m3`) + ChromaDB (vector storage)
  - **Knowledge Graph:** NetworkX directed graph (courses, prerequisites, programs, departments)
  - **Agent Router:** LLM classifier (`policy`, `relation`, `action`, `out_of_scope`)
  - **API:** FastAPI (`POST /ask`)
  - **Orchestration & Interface:** n8n self-hosted + Telegram Bot
  - **Upgrades:** Hybrid retrieval (BM25 + RRF), Roman Urdu direct prompting, n8n automated actions (leave application email draft, attendance calculator), Voice STT (Groq Whisper / faster-whisper) + TTS (edge-tts `ur-PK-UzmaNeural`).
- **Golden Rule:** Day 7 tak end-to-end working version chalna zaroori hai. Agar late hue to upgrades cancel karke pehle core aur evaluation lock karenge.

---

## 2. Kaam Karne Ka Tareeqa (Hardware Mode Rules)

1. **Roman Urdu:** Response Roman Urdu mein hona chahiye (Urdu in English alphabet, no Devanagari/Hindi).
2. **Hardware Mode:** AI step-by-step concepts aur logic samjhaye ga, hints dega, lekin core code Daniyal khud likhe ga. AI poori file spoonfeed nahi karega jab tak mechanical setup na ho.
3. **Setup Tasks:** Folder creation, venv, packages installation Antigravity se karwayi ja sakti hai, lekin verification hamesha command line par hogi.
4. **Terminal:** Windows `cmd` use karna hai (PowerShell execution policy masle se bachne ke liye, no WSL).
5. **Security:** API keys chat mein share nahi honge, sirf `.env` file mein rahenge jo `.gitignore` mein included hai.
6. **Git Discipline:** Roz ke aakhir mein aik git commit aur progress update.

---

## 3. Ab Tak Ka Progress (Completed Status)

- [x] Project idea chuni aur syllabus topics map kiye.
- [x] Scope aur 14-din ka roadmap tayyar.
- [x] Python 3.12.7 install aur verified.
- [x] Git install (version 2.55).
- [x] Project folder `D:\bahria-assistant` ready.
- [x] `git init` complete (master branch).
- [x] Folder structure tayyar:
  - `data/raw/`
  - `data/processed/`
  - `src/ingest/`
  - `src/rag/`
  - `src/kg/`
  - `src/agent/`
  - `src/voice/`
  - `src/api/`
  - `eval/`
  - `n8n/`
  - `docs/`
- [x] Files created: `README.md`, `requirements.txt`, `.env`, `.gitignore`.
- [x] Virtual environment `venv` bana aur activate ho raha hai.
- [x] Packages install: `pymupdf`, `python-dotenv`, `networkx`, `rank_bm25`, `fastapi`, `uvicorn`, `sentence-transformers`, `chromadb`, `torch`.
- [x] `pip freeze > requirements.txt` ho chuka hai.

---

## 4. Immediate Next Steps (Abhi Karne Wale Kaam)

### A. Import Check Verify
CMD mein run karke confirm karein:
```cmd
cd /d D:\bahria-assistant
venv\Scripts\activate
python -c "import pymupdf, chromadb, networkx, sentence_transformers, rank_bm25, fastapi, dotenv; print('OK')"
```
*(Note: Code mein `import pymupdf` use karna hai, `import fitz` nahi takay deprecation warning na aaye).*

### B. API Keys Setup
1. **Google Gemini:** `aistudio.google.com` se key lein.
2. **Groq:** `console.groq.com` se key lein.
3. `.env` file mein update karein:
   ```env
   GEMINI_API_KEY=your_key_here
   GROQ_API_KEY=your_key_here
   ```
4. Test script banayein `src/test_env.py` jo check kare ke keys load ho rahi hain (keys print kiye baghair).

### C. Git First Commit & Remote Push
1. `.gitignore` mein `*.code-workspace` add karein.
2. `git add .`
3. `git status` check karein (confirm karein ke `.env` aur `venv/` staged nahi hain).
4. `git commit -m "Initial setup: folder structure, venv, requirements"`
5. GitHub par private repo `bahria-assistant` bana kar remote add aur push karein:
   ```cmd
   git branch -M main
   git remote add origin <github-url>
   git push -u origin main
   ```

### D. PDFs Download & Text Copy Verification
1. Bahria portal se teen documents download karein:
   - *Student Hand Book Spring 2026*
   - *Admission Policy*
   - *BU Prospectus 2026*
2. Files ko `data/raw/` mein save karein.
3. Check karein ke text selectable/copyable hai ya scanned (OCR required).

---

## 5. Architectural Blueprints & Tech Stack

```
User (Telegram / Streamlit / Mic)
   |
[STT: Whisper] (voice ho to)
   |
n8n ---> FastAPI /ask
   |
Agent Router (LLM classify)
   |-----------------------------|----------------------------|
   v                             v                            v
  RAG                     Knowledge Graph                Action Tools
(ChromaDB)                  (NetworkX)             (n8n: email, calculator)
   |-----------------------------|----------------------------|
                                 v
                         LLM (Groq / Gemini)
                                 |
                 Jawab (Roman Urdu + Urdu script) + Sources
                                 |
                     [TTS: edge-tts] (voice reply)
```

### Free Resources & Tooling:
| Task | Tool | Remarks |
|---|---|---|
| PDF Extraction | PyMuPDF (`pymupdf`) | Page-wise extraction |
| Embeddings | `paraphrase-multilingual-MiniLM-L12-v2` / `bge-m3` | Local, multilingual |
| Vector DB | ChromaDB | Local, persistent |
| Keyword Search | `rank_bm25` | Hybrid retrieval |
| LLM | Google Gemini / Groq free tier | Multi-provider fallback chain |
| Knowledge Graph | NetworkX | Course prerequisites, curriculum |
| API | FastAPI + Uvicorn | `/ask` endpoint |
| Automation | n8n (self-hosted) | Telegram trigger + email actions |
| STT | Groq Whisper / `faster-whisper` | Urdu language transcription |
| TTS | `edge-tts` (`ur-PK-UzmaNeural`) | Natural Urdu voice synthesis |

---

## 6. LLM Provider Fallback Chain (Priority Order)

1. **Google Gemini (AI Studio):** Primary (1M context, multilingual)
2. **Groq:** Fast inference, llama3/qwen models
3. **Mistral (La Plateforme):** Multilingual fallback
4. **NVIDIA NIM (`build.nvidia.com`):** Fast API access
5. **Cerebras:** Speed fallback
6. **OpenRouter:** Free models fallback

---

## 7. Complete 14-Day Timeline

- **Hafta 1 (Core - Mandatory):**
  - Day 1: Setup + PDF extraction + chunking (`extract.py`, `chunks.json`)
  - Day 2: Embeddings + ChromaDB + basic RAG (`answer.py`)
  - Day 3: Prompt engineering + citations (V1, V2, V3 prompts)
  - Day 4: Knowledge Graph (Course prerequisites in NetworkX)
  - Day 5: Agent router + FastAPI (`/ask`)
  - Day 6-7: n8n + Telegram integration (End-to-End working milestone)
- **Hafta 2 (Upgrades):**
  - Day 8-9: Hybrid retrieval (BM25 + Dense embeddings) + comparison
  - Day 10: Roman Urdu fine-tuning & prompt control
  - Day 11: n8n actions (leave request draft, attendance calculator)
  - Day 12: Voice pipeline (Whisper STT + edge-tts TTS)
  - Day 13: Evaluation with 60 benchmark questions
  - Day 14: Report, architecture diagrams, demo practice
