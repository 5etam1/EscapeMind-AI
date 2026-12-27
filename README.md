# EscapeMind AI

**Turn knowledge into adventure.** A learning lab has lost access to its knowledge base. Restore the system by retrieving evidence, rebuilding a broken pipeline and choosing the right repair. The goal is to help students apply Generative AI concepts and leave with a focused revision plan.

![Cinematic V2 entrance](screenshots/cinematic-v2/01-entrance.jpg)

## The mission

| Room | What the player does |
| --- | --- |
| 1 · The Archive | Answer three conceptual questions to recover the first key. |
| 2 · Signal Vault | Search the lab for four pieces per puzzle, then drag or tap them into order. |
| 3 · Core Repair | Solve three scenarios, collect the last key and unlock the learning report. |

Egyptian Arabic explanations keep technical terms in English. Each puzzle starts at 10 points and loses 3 per wrong answer, down to zero. Two hints, the original source and an explanation unlock progressively. The final report shows the score out of 90, room totals, mistakes, hints and revision links.

| The Archive | Signal Vault | Core Repair |
| --- | --- | --- |
| ![Archive](screenshots/cinematic-v2/04-archive.jpg) | ![Ordering](screenshots/cinematic-v2/07-sequence.jpg) | ![Repair](screenshots/cinematic-v2/09-repair.jpg) |

## Play locally

Use Python (tested on Windows with 3.14.2) and Git. Run these commands in PowerShell.

```powershell
git clone https://github.com/mEissa2254/EscapeMind-AI.git
cd EscapeMind-AI
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py
```

- **Demo** — Select RAG and Demo. Nine bundled puzzles use the same scoring and memory as Live. No API key or local index is required. The welcome screen may try to warm the Live worker in the background.
- **Live** — Choose a topic after rebuilding the index below. Copy `.env.example` to `.env`, set `GOOGLE_API_KEY` locally and restart Streamlit. Generation needs internet access and available Gemini quota.

## Data processing and retrieval

Sources are [Microsoft Generative AI for Beginners](https://github.com/microsoft/generative-ai-for-beginners) and four course videos ([1](https://www.youtube.com/watch?v=5TjGg3dFJTs), [2](https://www.youtube.com/watch?v=g1UvUzZhB4o), [3](https://www.youtube.com/watch?v=_ElE59Bg7Ss), [4](https://www.youtube.com/watch?v=1xAJrym1bkQ)). Microsoft excerpts in the fixtures and evaluation are covered by the [included MIT notice](MICROSOFT-LICENSE.txt). Video transcripts and derived indexes are excluded.

```mermaid
flowchart TD
  A[YouTube captions via YoutubeLoader] --> C[Clean text and retain source metadata]
  B[Microsoft Markdown lessons] --> C
  C --> D[Recursive splitting: 1000 characters, 200 overlap]
  D --> E[Sentence Transformers: multilingual E5 small]
  E --> F[(Local FAISS index)]
  G[Topic, room and review concepts] --> H[Encode search queries with E5]
  H --> F
  F --> I[Retrieved passages and chunk IDs]
  I --> J[LangChain prompt and Gemini Flash Lite]
  J --> K[Pydantic parsing and source evidence checks]
  K --> L[Validated room]
```

The Python pipeline uses `intfloat/multilingual-e5-small` with normalized vectors and separate passage and query prefixes. Live generation uses `gemini-3.1-flash-lite` with low thinking, a 120-second client timeout and a 300-second room deadline.

### Rebuild Live data

Use a separate local clone for rebuilding. Only process materials you have permission to access. Run from the repository root after installation, with the virtual environment activated.

```powershell
.\.venv\Scripts\Activate.ps1
New-Item -ItemType Directory -Force data/raw/youtube, data/raw/microsoft, data/processed
python src/youtube_data_loader.py
python src/microsoft_data_loader.py
# Confirm four lecture files and eleven lesson files before continuing.
python src/preprocessing.py
python src/chunking.py
python src/embeddings.py
python src/vector_store.py
python -m streamlit run frontend/app.py
```

The loaders reuse existing files. Caption availability and upstream edits can change chunk IDs. The release contains only Demo source metadata in `data/processed/chunks.json`. Chunking replaces that file locally. Keep the rebuild private and use the original checkout for stable Demo links. Only load a FAISS index you built and trust.

## System architecture and game flow

```mermaid
flowchart TD
  UI[Streamlit and Cinematic V2 JS/CSS] --> M[Topic and mode selection]
  M --> B[Briefing and session state]
  B --> D{Room source}
  D -->|Demo| F[Local RAG puzzle fixtures]
  D -->|Live| W[Isolated generation worker]
  W --> R[FAISS retrieval, Gemini and validation]
  R -->|Failure| T[Retry or pause for Demo]
  T --> D
  R -->|Success| P[Current room and puzzle]
  F --> P
  P --> G[Python answer validation and scoring]
  G -->|Wrong| H[Record attempt and unlock assistance]
  H --> P
  G -->|Correct| A[Save points and history]
  A -->|More puzzles| P
  A -->|Room complete| K[Collect key and update Player Memory]
  K -->|Next room| D
  K -->|Three keys| V[Victory and personalized report]
  V -->|Play again| B
  V -->|Menu| M
```

**Adaptive learning.** Player Memory groups solved puzzles by concept. An average of one attempt is Strong, above one and below three is Practice, and three or more is Weak. Live passes up to three concepts into the next room, prioritizing Weak over Practice. Demo keeps its puzzles fixed. Both modes use actual history for the report.

## Evaluation

| Run | Observed result |
| --- | --- |
| Offline Demo with deliberate errors | 9 puzzles, 3 keys, 6 mistakes, 5 hints. Room scores 27, 24 and 21. Total 72/90. |
| Offline Demo without errors | 9 puzzles, 3 keys, 90/90. No revision links needed. |
| Recorded Live RAG evaluation | 41 checks passed. 9 puzzles, 3 keys, 8 deliberate mistakes, 6 hints, 68/90. |

The saved Live test used known answers. Across two starts, three of six room requests succeeded. Total request wait was 111.985 seconds, including 63.172 seconds in 11 generation calls. All nine accepted excerpts matched retrieved text. This measures software behavior, not student learning or factual accuracy. See the [original report in Arabic](live-rag-20261227-185941.md) and [recorded results](live-rag-20261227-185941.json).

Run `python tests/test_cinematic_demo.py` for the two Demo paths and `python tests/test_generation_offline.py` for mocked generation. The older AppTest scripts target native Streamlit widgets and do not verify the Cinematic V2 browser controls.

## Repository guide

| Path | Contents |
| --- | --- |
| `frontend/`, `assets/` | Streamlit entry point, session controls, worker, cinematic interface and scenes |
| `src/` | Loaders, preprocessing, retrieval, generation, schemas, scoring and memory |
| `data/demo/rag/`, `data/processed/` | Fixed rooms and minimal link metadata |
| `tests/` | Offline checks for generation, loading and gameplay |
| `screenshots/cinematic-v2/` | Selected desktop and mobile views |

## Limitations and next steps

Game progress lasts for the Streamlit session. Live latency varies, and evidence checks cannot guarantee an unambiguous puzzle. Demo covers RAG only. Future work includes classroom evaluation, more curated Demo topics, stable source identifiers and PDF or notebook ingestion.

