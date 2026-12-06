<div align="center">

# 🎓 BUAi — Bahria University Smart Assistant

**Ask Bahria's official documents anything — in English, Roman Urdu or Urdu — and get an answer with the exact document and page it came from.**

![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React%20%2B%20Vite-frontend-61DAFB?logo=react&logoColor=black)
![ChromaDB](https://img.shields.io/badge/ChromaDB-vector%20store-FF6F00)
![Languages](https://img.shields.io/badge/Languages-EN%20%7C%20Roman%20Urdu%20%7C%20Urdu-22c55e)

<img src="docs/screenshots/02-answer-english.png" alt="BUAi answering an attendance question with citations" width="860">

</div>

---

## ✨ What it does

Students rarely read long handbooks, so the answers to simple questions ("What is the attendance rule?", "How much is the late fee?") stay buried in PDFs. **BUAi** answers them directly from the official documents and always shows its source.

- 🔎 **Hybrid retrieval**: semantic search (BGE-M3 embeddings in ChromaDB) combined with keyword search (BM25) using Reciprocal Rank Fusion.
- 🕸️ **Knowledge Graph**: 129 hand-curated facts across 40 subjects (fees, grading, scholarships, penalties…) for exact numbers that tables in PDFs make hard to extract.
- 🌐 **Three languages**: English, Roman Urdu and Urdu script; the reply follows the language of the question.
- 📌 **Citations on every answer**: document name and page number.
- 🙅 **Honest refusals**: if the answer is not in the documents, it says *"I don't know"* instead of inventing one.
- 🔁 **LLM fallback chain**: Gemini models first, Groq models as emergency backup.
- 🖥️ **Interfaces**: React UI (BUAi 2.0), a lightweight plain HTML UI and a Discord bot, all calling the same API.

## 🧠 Architecture

```mermaid
flowchart LR
    U[Student question<br/>EN / Roman Urdu / Urdu] --> L[Language detection]
    L --> R[Hybrid retrieval]
    L --> K[Knowledge Graph lookup]
    subgraph R_[ ]
      direction TB
      D[(ChromaDB<br/>BGE-M3 embeddings)]
      B[BM25 index]
    end
    R --> D
    R --> B
    D --> F[RRF fusion<br/>top-5 chunks]
    B --> F
    F --> P[Prompt:<br/>KG facts + chunks]
    K --> P
    P --> M[LLM with fallback<br/>Gemini → Groq]
    M --> A[Answer + citations<br/>or "I don't know"]
    A --> UI[React UI · Web UI · Discord bot]
```

**Data:** 5 official documents (handbook, admission policy, anti-plagiarism policy, drug policy handbook, prospectus) → 832 chunks, each with `doc_name`, `page`, `section_title`, `text`.

## 📊 Evaluation

60 questions (English 18, Roman Urdu 16, Urdu 16, plus 10 whose answer is *not* in the documents). The correct `(document, page)` for each question was taken from the knowledge-graph facts, with ±1 page tolerance.

**Retrieval, top-5 (50 answerable questions)**

| Method | Hit@5 | MRR |
|---|---|---|
| Dense only (BGE-M3) | 46 / 50 | 0.82 |
| **Hybrid (BGE-M3 + BM25, RRF)** | **48 / 50** | **0.83** |

| Language | Dense | Hybrid |
|---|---|---|
| English | 17/18 (0.89) | 18/18 (0.93) |
| Roman Urdu | 14/16 (0.73) | 15/16 (0.71) |
| Urdu | 15/16 (0.84) | 15/16 (0.84) |

**End-to-end answers (60 questions)**

| Metric | Result |
|---|---|
| Answers returned | 60 / 60 |
| Correct citation (50 answerable) | 48 / 50 |
| Declined when answer not in documents | 10 / 10 |
| Key facts checked against the KG | 5 / 5 |
| Average response time | ~2 s |

> **Honest notes:** the hybrid gain is small (2 questions); BM25 helps on exact tokens such as "85%", and does nothing for Urdu-script questions because the documents are in English. "Correct citation" means the right document/page was cited, not that the whole answer was judged correct. Known misses: one vague Roman Urdu question and one campus-address question.
> Re-run: `python eval/run_retrieval_eval.py` and `python eval/run_answer_eval.py`.

## 🖼️ Screenshots

| Home | Roman Urdu | Urdu |
|---|---|---|
| <img src="docs/screenshots/01-welcome.png" width="280"> | <img src="docs/screenshots/03-answer-roman-urdu.png" width="280"> | <img src="docs/screenshots/04-answer-urdu.png" width="280"> |

| Refusal (not in documents) | Knowledge sources |
|---|---|
| <img src="docs/screenshots/05-refusal.png" width="420"> | <img src="docs/screenshots/06-documents.png" width="420"> |

## 🚀 Quick start

**Requirements:** Python 3, Node.js, and free API keys for Gemini (and optionally Groq).

```powershell
# 1) Clone and set up Python
git clone https://github.com/dani70-cyber/bahria-assistant.git
cd bahria-assistant
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# 2) Create a .env file in the project root with your own keys
#    (never commit it; .env is in .gitignore)
#    GEMINI_API_KEY=...
#    GROQ_API_KEY=...        # optional backup

# 3) Check the LLM chain
python src\rag\llm.py

# 4) Start the backend
uvicorn main:app --app-dir src\api --host 127.0.0.1 --port 8000
```

```powershell
# 5) In a second terminal: start the React UI
cd web-react
npm install
npm run dev          # http://localhost:5173
# if Vite complains about a stale lock:  npm run dev -- --bypass-lock
```

The plain HTML UI is also served at `http://127.0.0.1:8000`.

**Try a question from the terminal** (stop the server first):

```powershell
python src\rag\answer.py "late fee kitni hai?"
```

> **Data is not stored in the repo.** `data/raw/` (PDFs), `data/processed/` and `data/chroma/` are git-ignored. Put the five PDFs in `data/raw/`, build `data/processed/chunks.json` with the scripts in `src/ingest/`, then rebuild the vector index (about 7–8 minutes):
> `python src\ingest\embed_store.py`

## 🔌 API

| Endpoint | Purpose |
|---|---|
| `POST /ask` | Question in, answer + sources out |
| `GET /health` | Backend status |
| `GET /stats` | Chunk count, KG size, document info |
| `GET /documents` | Knowledge sources list |

## 📁 Project structure

```
bahria-assistant/
├── src/
│   ├── ingest/     # PDF extraction, chunking, embedding into Chroma
│   ├── rag/        # retrieve.py (hybrid), answer.py, llm.py, lang.py
│   ├── kg/         # knowledge graph: kg_data.py, kg.py, urdu_keywords.py
│   ├── api/        # FastAPI app (main.py, stats.py)
│   └── bot/        # Discord bot (Telegram code included, untested)
├── web-react/      # BUAi 2.0 React + Vite UI
├── web/            # lightweight plain HTML/JS UI
├── eval/           # 60 questions, evaluation scripts and results
├── docs/           # screenshots and build notes
└── requirements.txt
```

## ⚠️ Limitations

- The knowledge graph is small and hand-curated, and topics are matched by keywords, so Urdu spellings that are not in `urdu_keywords.py` can be missed.
- Table pages in the prospectus are not reliably readable by OCR, so those facts were curated by hand.
- Answers are only as good as the five documents; nothing outside them is answered.
- Free LLM tiers have daily and per-minute limits, so the server handles one question at a time.

## 🔭 Future work

- Open the cited PDF page directly from an answer.
- Student-portal (LMS) connector with proper permission.
- Follow-up questions with conversation memory.
- Larger, automatically built knowledge graph and more Urdu keyword coverage.
- Single-server deployment (serve the React build from FastAPI).

## 🛠️ Tech stack

Python · FastAPI · Uvicorn · PyMuPDF · sentence-transformers (BAAI/bge-m3) · ChromaDB · rank-bm25 · NetworkX · Google Gemini · Groq · React · Vite · discord.py

## 👤 Author

**Muhammad Daniyal Nasir** — BSCS, Bahria University Lahore · Artificial Intelligence course semester project.