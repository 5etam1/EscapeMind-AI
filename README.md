# EscapeMind AI — Turn Knowledge Into Adventure

![EscapeMind AI cover showing the lab entrance and a glowing neural network](assets/images/escapemind-cover.jpg)

<div dir="rtl">

إنت جوّه AI Lab حصل فيه عطل، وطريقك للخروج محتاج ٣ مفاتيح. اختار واحد من ٨ Topics في مجال الـ Generative AI، وابدأ مغامرتك في ٣ أوض مقفولة و٩ ألغاز مبنية على محتوى الكورس. فتّش عن الأجزاء المستخبّية، رتّب الخطوات، وحل المشكلات عشان ترجع المعمل يشتغل. في الـ Live Mode، اللعبة بتتكيّف مع مستواك وبتساعدك تراجع المفاهيم اللي محتاجة تقوية. وفي النهاية، هتعرف نقاط قوتك وضعفك وإيه المصادر اللي ترجع تذاكر منها، وكمان هيكون معاك AI Tutor يساعدك تفهم أي مفهوم لسه مش واضح.

</div>

Something’s gone wrong in the AI lab. **Three locked rooms, nine puzzles and three keys** stand between you and the exit. Choose one of eight Generative AI topics to start your adventure. Search for hidden fragments, put steps in order and solve problems based on the course material to get the lab running again. In Live Mode, the game adapts to your performance and helps you review concepts you find challenging. At the end, your report highlights your strengths, shows where you need more practice and points you to resources to review. You can also ask the AI Tutor about anything that’s still unclear.

[Play locally](#play-locally) · [Explore the rooms](#inside-the-lab) · [RAG architecture](#rag-architecture) · [Evaluation](#evaluation) · [Repository map](#repository-map)

## Inside the lab

| 01 · The Archive | 02 · Signal Vault | 03 · Core Repair |
| :--- | :--- | :--- |
| ![The Archive with a multiple-choice puzzle](screenshots/cinematic-v2/04-archive.jpg) | ![Signal Vault with four fragments to arrange](screenshots/cinematic-v2/07-sequence.jpg) | ![Core Repair with a practical decision](screenshots/cinematic-v2/09-repair.jpg) |
| **Recognize the concept.** Which technique lets a chatbot use private company files? | **Rebuild the process.** Find four hidden fragments, then drag and drop or tap them into order. | **Make the call.** A fluent answer misses the point. Which metric would reveal the failure? |

Solve three puzzles to earn each key. A puzzle starts at **10 points** and loses 3 per mistake, down to zero. Mistakes progressively unlock two hints, a source link and an explanation. Hints and explanations use Egyptian Arabic with English technical terms.

## RAG architecture

**Retrieval-Augmented Generation (RAG)** gives Gemini course evidence for each room. In Live Mode, the same topic prompts three different searches: definitions in the Archive, ordered steps in Signal Vault and practical decisions in Core Repair.

### Build the knowledge base offline

```mermaid
flowchart LR
    S["4 lectures<br/>11 lessons"] --> L["Load captions<br/>and Markdown"]
    L --> P["Clean text<br/>keep sources"]
    P --> C["Split into chunks<br/>assign IDs"]
    C --> E["E5 passage<br/>embeddings"]
    E --> F[("FAISS<br/>vector store")]
    classDef prep fill:#f1f5f9,stroke:#7890a6,color:#142f46
    classDef store fill:#103451,stroke:#103451,color:#ffffff
    class S,L,P,C,E prep
    class F store
```

The loaders preserve the original lesson or video URL. Each chunk gets an ID so a puzzle can cite a passage and the report can link back to its source.

### System architecture

[Agent responsibilities and data flow](docs/AGENTS_ARCHITECTURE.md) · One room is generated at a time.

```mermaid
flowchart TD
    subgraph RAG["LIVE RAG"]
        direction LR
        R["1 · Retrieval<br/>FAISS semantic search"] --> P["2 · Augmentation<br/>Add retrieved context<br/>to the prompt template"]
        P --> G["3 · Generation<br/>Gemini 3.1 Flash-Lite"]
    end
    subgraph INPUT["LIVE QUERY"]
        direction LR
        Q["Selected topic + room goal"] --> F["Player Memory focus"] --> E["E5 query embedding"]
    end
    INPUT --> RAG
    RAG --> O["Pydantic Output Parser"]
    O --> V["Source validation<br/>Check IDs and evidence"]
    V -->|Generated room| U["Play room in Streamlit"]
    D["Demo Mode<br/>Saved JSON rooms"] --> U
    U --> M["Player Memory<br/>Attempts by concept"]
    M -->|Next Live room| INPUT
    M -->|Three keys| T["Final report + tutor"]
    classDef stage fill:#0e4569,stroke:#0e4569,color:#ffffff
    classDef support fill:#f1f5f9,stroke:#8198ab,color:#112f46
    classDef demo fill:#fff5da,stroke:#ba8632,color:#68420d
    class R,P,G stage
    class Q,F,E,O,V,U,M,T support
    class D demo
    style INPUT fill:#f7fafc,stroke:#9fadb9,color:#102f49
    style RAG fill:#e9f3fc,stroke:#5484ac,color:#102f49
```

**LangChain execution** · `Prompt | LLM | Output Parser`

[The generator](src/puzzle_generator.py) invokes each stage separately to measure latency and isolate failures. FAISS searches vectors. Gemini reads the **retrieved context** (text and chunk IDs), room instructions and JSON schema. Two checks run before the room opens.

1. **Structure.** The [Pydantic schemas](src/schemas.py) require three puzzles and enforce rules such as using each ordering index exactly once.
2. **Evidence.** The cited ID must belong to the retrieved set. The quote must match a continuous passage in that chunk after whitespace normalization.

A failed check triggers one corrective retry with the same passages. A second failure stops the room from opening. Demo loads fixed JSON instead of generating rooms.

### Sources and configuration

**Tips Hindawi · Generative AI Internship** supplied four YouTube lectures.

| Lecture | Topic |
| --- | --- |
| 1 | [Understanding Transformers](https://youtu.be/1xAJrym1bkQ) |
| 2 | [Using LLMs and Pretrained Models from Hugging Face](https://youtu.be/_ElE59Bg7Ss) |
| 3 | [Retrieval-Augmented Generation (RAG) Explained](https://youtu.be/g1UvUzZhB4o) |
| 4 | [LangChain Explained](https://youtu.be/5TjGg3dFJTs) |

Eleven [selected lessons](src/microsoft_data_loader.py) from [Microsoft Generative AI for Beginners](https://github.com/microsoft/generative-ai-for-beginners) add examples and explanations. See the [Microsoft MIT notice](MICROSOFT-LICENSE.txt) for included excerpts.

| Component | Configuration used in the recorded build |
| --- | --- |
| Corpus | 15 documents → 582 chunks |
| [Chunking](src/chunking.py) | RecursiveCharacterTextSplitter · 1,000 characters · target overlap 200 |
| [Embeddings](src/embeddings.py) | Sentence Transformers · `intfloat/multilingual-e5-small` · 384 dimensions · normalized vectors |
| [Vector store](src/vector_store.py) | Local FAISS · squared L2 distance · lower is closer |
| [Retrieval](src/retriever.py) | Same E5 model for `passage:` and `query:` · 8 general results or 5 general + 3 focused, deduplicated by ID |
| Generation | `gemini-3.1-flash-lite` · low thinking · 120 s client timeout · 300 s room deadline |

**Why E5?** Counting tokens before truncation showed that 534 of 582 chunks exceeded multilingual MiniLM’s 128-token limit. The longest E5 input was 379 tokens including its passage prefix, within the 512-token limit. We kept the original chunks intact.

## Adaptive learning

[Player Memory](src/player_memory.py) records how many attempts each concept took, including the correct attempt. The session history also records each mistake. An average of 1 attempt is **Strong**, above 1 and below 3 is **Practice**, and 3 or more is **Weak**.

[Adaptive retrieval](src/game_logic.py) uses that history to select up to three concepts, Weak first. When the retrieved evidence supports it, the next Live room can revisit a concept in a new format. Demo tracks progress but keeps the puzzles fixed.

> **From the recorded run:** choosing RAG versus fine-tuning first appeared as a concept question, then returned in an ordering puzzle and a scenario. Four attempts across three puzzles put it in Practice.

| Finding the fragments | Reviewing the mission |
| --- | --- |
| ![Exploring the lab for hidden fragments](screenshots/cinematic-v2/06-search.jpg) | ![Personalized learning report with concept groups and review links](screenshots/cinematic-v2/11-report.jpg) |

The **final learning report** shows room scores, mistakes, hints and links to the original lessons.

- **[Report Tutor](frontend/report_agent.py)** answers follow-ups from the report and available material. Try “What are my weak concepts?” With a key configured, Gemini may help select a source.
- **[Mission Audit Agent](tools/mission_audit_agent/README.md)** reads a saved run and produces local HTML and JSON summaries, including the share of puzzle references found in the local index.

## Evaluation

### Retrieval quality

The [evaluation script](src/retrieval_evaluation.py) specifies `gemini-3.8-flash` as a relevance judge. Five Arabic and English queries each retrieved four passages. This diagnostic uses **k = 4**, distinct from the Live room budget.

| Metric | Recorded calculation | Result |
| --- | --- | ---: |
| Hit Rate@4 | 4 of 5 queries had at least one useful passage | 80% |
| Precision@4 | 9 of 20 retrieved passages were relevant | 45% |
| Mean reciprocal rank | Four first-rank hits and one miss | 0.80 |

The query comparing Agents and Chains missed entirely. The four hits ranked well, but 11 of 20 passages added no relevant evidence. Five queries are too few to estimate performance across the course.

### Gameplay and model performance

| Check | Observed result |
| --- | --- |
| [Cinematic Demo](tests/test_cinematic_demo.py) | Perfect run **90/90**. Six deliberate mistakes and five hints gave **72/90**. Both earned three keys. |
| [Recorded Live run](live-rag-20261227-185941.md) | **41 checks passed** · 9 puzzles · 3 keys · 8 deliberate mistakes · 6 hints · **68/90** |
| Source validation | All 9 accepted quotes matched their chunks. Two ordering puzzles still allowed more than one plausible sequence. |
| [Worker timings](live-rag-20261227-185941.json) | Across two starts, 3 of 6 room requests succeeded. Total wait was 111.985 s, including 63.172 s in 11 generation calls. |

**Model selection.** We switched to Gemini 3.1 Flash-Lite with low thinking for interactive generation. The timings above cover that configuration only. No controlled comparison with the previous model was recorded.

**Background preloading.** The welcome screen starts a [persistent Python worker](frontend/live_room.py) that loads E5 and FAISS while the player reads the briefing. Later rooms reuse the worker and cached index.

The automated runs used known answers. They measure application behavior, not student learning. The Demo checks exercise game state without testing browser gestures.

## Play locally

**Stack** · Python, Streamlit Components v2, JavaScript, CSS, LangChain, Sentence Transformers, FAISS, Gemini and Pydantic.

Use Git and Python in PowerShell. The project was tested on Windows with Python 3.14.2.

```powershell
git clone https://github.com/mEissa2254/EscapeMind-AI.git
cd EscapeMind-AI
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py
```

**Demo Mode** · Select **RAG**, then **Demo Mode → Enter the Lab → Begin Mission**. No key or local index is required for the nine saved puzzles. Use **Play Again** after finishing.

**Presentation tip:** Make two mistakes on the first puzzle, then solve it. Open the final report to show how three attempts affect the concept label and review links.

<details>
<summary><strong>Live Mode · Configure Gemini and rebuild the private index</strong></summary>

Use a separate clone for Live. The published `data/processed/chunks.json` contains only Demo link metadata. Rebuilding overwrites it, and new chunk IDs can break saved Demo links.

From that clone’s root, repeat the environment setup above. Copy the template once, then set `GOOGLE_API_KEY` in your local `.env`. Keep it private.

```powershell
Copy-Item .env.example .env
$py = ".\.venv\Scripts\python.exe"
New-Item -ItemType Directory -Force data/raw/youtube, data/raw/microsoft, data/processed
& $py src/youtube_data_loader.py
& $py src/microsoft_data_loader.py
```

Confirm four lecture files and eleven lesson files before continuing. The loaders reuse local files. Only process materials you have permission to use. Caption availability and upstream revisions can change the corpus.

```powershell
& $py src/preprocessing.py
& $py src/chunking.py
& $py src/embeddings.py
& $py src/vector_store.py
& $py -m streamlit run frontend/app.py
```

Choose a topic, select **Live Mode**, then enter the lab. Generation requires internet access and available Gemini quota. Load only a trusted, locally built FAISS index. Keep transcripts, generated chunks, embeddings and vector stores out of commits.

</details>

<details>
<summary><strong>Run the offline checks and inspect a saved mission</strong></summary>

```powershell
.\.venv\Scripts\python.exe tests/test_cinematic_demo.py
.\.venv\Scripts\python.exe tests/test_generation_offline.py
.\.venv\Scripts\python.exe -B tools/mission_audit_agent/run_audit.py live-rag-20261227-185941.json
```

The [mock generation check](tests/test_generation_offline.py) exercises retries, retrieval limits and cache reuse without calling Gemini. The audit runs locally by default. Keep its generated `out/` folder private.

</details>

## Repository map

<details>
<summary><strong>Published repository layout and file responsibilities</strong></summary>

```text
EscapeMind-AI/
├── .github/workflows/ci.yml         Dependency, syntax and JSON checks
├── assets/
│   ├── images/                      Six lab scenes and the README cover
│   └── styles/                      backdrop.css, scene.css, welcome.css
├── data/
│   ├── demo/rag/                    room1.json, room2.json, room3.json
│   └── processed/chunks.json        Minimal Demo source metadata
├── docs/AGENTS_ARCHITECTURE.md      System boundaries and agent responsibilities
├── frontend/
│   ├── app.py                       Streamlit session, actions and report
│   ├── room_session.py              Room loading and puzzle progression
│   ├── live_room.py                 Persistent generation worker
│   ├── report_agent.py              Report tutor and source selection
│   ├── terminal.py                  Python and browser component bridge
│   ├── cinema.js, icons.js          Interactions and UI helpers
│   └── cinema.css, stage.css        Component and page styling
├── screenshots/cinematic-v2/        16 desktop and mobile captures
├── src/
│   ├── lectures.py                  Lecture IDs, titles and review links
│   ├── youtube_data_loader.py       Lecture transcripts and metadata
│   ├── microsoft_data_loader.py     Selected Markdown lessons
│   ├── preprocessing.py             Source-specific cleaning
│   ├── chunking.py                  Text splitting and chunk IDs
│   ├── embeddings.py                Token checks and E5 encoding
│   ├── vector_store.py              FAISS construction
│   ├── retriever.py                 Query encoding and vector search
│   ├── retrieval_evaluation.py      Relevance judging and metrics
│   ├── puzzle_generator.py          Prompts, parsing and evidence checks
│   ├── schemas.py                   Typed room and puzzle contracts
│   ├── game_logic.py                Scoring, validation and review focus
│   └── player_memory.py             Per-concept performance
├── tests/
│   ├── test_cinematic_demo.py       Two scripted Demo paths
│   ├── test_generation_offline.py   Mock generation and retries
│   └── test_demo.py, test_live_loading.py   Legacy widget tests
├── tools/mission_audit_agent/
│   ├── run_audit.py                 Session audit and local reports
│   └── README.md, .gitignore        Usage and output exclusions
├── live-rag-20261227-185941.md      Live evaluation report
├── live-rag-20261227-185941.json    Recorded checks and timings
├── .env.example, .gitignore
└── README.md, requirements.txt, MICROSOFT-LICENSE.txt
```

</details>

## Limits and next steps

Progress lasts for the Streamlit session. Demo covers RAG only, and Live latency varies. Next steps are a larger bilingual retrieval benchmark, instructor review of puzzle ambiguity, browser tests for touch and drag interactions, and stable source IDs for new PDF and notebook material.

### 👩‍💻 Project Authors

- Khetam Mohamed — Co-developer
- Malak Eissa — Co-developer
