# EscapeMind AI agent architecture

[Setup and commands](../README.md) · [Audit CLI](../tools/mission_audit_agent/README.md)

The application uses explicit Python control flow. Streamlit owns game state, a worker generates one room per request, and the tutor answers after completion. A retrieval judge and a mission auditor run independently. There is no autonomous agent loop, agent registry or model-selected tool execution in these paths.

## System boundaries

```mermaid
flowchart TD
    U[Player] --> JS[Cinematic component]
    JS -->|action and revision| A[Streamlit app.act and play]
    A -->|Demo| D[Validate local room JSON]
    A -->|Live| W[RoomRequest and subprocess]
    W --> M[Compute focus from history]
    M --> R[E5 query and FAISS search]
    R --> G[Gemini Game Master]
    G --> V[Parse schema and check evidence]
    V -->|one correction on invalid output| G
    V -->|valid room| S[Python scoring and game state]
    D --> S
    W -->|error| F[Retry, cancel or pause for Demo]
    F --> A
    S -->|more puzzles or rooms| A
    S -->|completed| P[Victory and learning report]
    P --> T[Report tutor]
    T -->|optional candidate selection| K[Gemini key router]
    K -->|validated key or fallback| T
    T -->|local text and metrics| JS
    C[Local JSON sources] --> T
    subgraph Independent commands
      B[Ingestion and index build] --> I[Local FAISS index]
      I --> J[Retrieval judge]
      J --> O[Console metrics]
      H[Recorded session JSON] --> Q[Mission audit CLI]
      Q --> L[HTML, JSON and SQLite ledger]
      Q -->|explicit send| E[SMTP]
    end
    I --> R
    C --> Q
```

The diagram shows data dependencies. The CLI reads a supplied file. No victory callback writes a session export or invokes the auditor. The judge's results do not change the player's score.

## Runtime roles and contracts

### 1. Game controller and browser bridge

**Implementation:** [app.py](../frontend/app.py) (`act`, `ensure_room`, `monitor`, `play`, `summary`), [terminal.py](../frontend/terminal.py) and [cinema.js](../frontend/cinema.js). Deterministic, with no prompt or model.

- **Inputs and outputs.** The browser sends an action with `op`, optional `value` and `rev`. Python produces a screen dictionary and the selected scene image. `terminal.render` joins `icons.js` and `cinema.js` in a Streamlit v2 component. `stage.css` styles the outer stage.
- **State.** `st.session_state` holds the current game, briefing, revision, last selected slot and saves keyed by `(topic, mode)`. `menu` cancels outstanding work before saving. `resume` restores a slot. A new game starts its own history. No durable player database is used.
- **Controls.** `act` drops stale revisions and checks topic, mode and Demo availability. `room_session.answer` checks the history-length/attempt token and rejects an incomplete search board. Room 2 uses `terminal.prepare_sites` and `room_session.get_board` to track sites, found pieces and selected order. Choice indices and ordering are checked in Python.
- **Human decisions.** Players select a topic and mode, inspect objects, answer, continue, cancel, retry, resume or switch to Demo. Users open the report and submit tutor questions. The application does not ask a person to approve each generated room.

### 2. Scoring and adaptive memory

**Implementation:** [room_session.py](../frontend/room_session.py), [game_logic.py](../src/game_logic.py) and [player_memory.py](../src/player_memory.py). These functions have no LLM, system prompt or external storage.

`create_game_state` initializes the run. `new_game` adds mode, feedback, error and board. `load_room` validates the Demo fixture into `room_data` before `get_current_room` can import the generator. Live generates a room when that cache is empty.

`submit_answer` accepts an option index or a permutation of four indices. Invalid/incomplete submissions are rejected before charging an attempt. Valid wrong attempts append answer text and unlock hint 1, hint 2, the resource and then an explanation. The Demo UI can substitute the first clue from `app.DEMO_CLUES`. Correct answers earn `max(10 - 3 * wrong_attempts, 0)`.

A solved history entry contains `room`, zero-based `puzzle`, `concept`, `question`, `wrong_answers`, `correct_answer`, `attempts`, `points` and `source_chunk_id`. A completed room adds a key. After the third, `completed` gates victory. Feedback precedes the next screen. `summary` builds room totals, mistakes, percentage, links and memory.

| Average attempts per solved concept | Bucket in `get_player_memory` |
| --- | --- |
| Exactly 1 | `strong_concepts` |
| Greater than 1 and below 3 | `practice_concepts` |
| At least 3 | `weak_concepts` |

`get_current_room` concatenates weak then practice labels and takes the first three. This is per-game aggregation over solved history. There is no training step or stored learner profile.

### 3. Live generation worker

**Implementation:** [live_room.py](../frontend/live_room.py) (`preload`, `get_worker`, `RoomRequest`, `classify`, `close_worker` and the script entry point). This is a process manager with no prompt.

1. Welcome can start a daemon thread to launch the same file using `sys.executable`. The child initializes the vector store and writes a JSON readiness or error message. Diagnostics go to stderr.
2. A request thread acquires the module-wide lock, waits for readiness if necessary and writes one JSON line containing `topic`, `current_room` and `history`. Requests share one worker per server process and are serialized.
3. The child reconstructs a Live game with `new_game` and the payload, then calls `load_room`. It returns either a serialized room or an error label. The parent validates the returned room against `ROOM_TYPES[number]`.
4. `app.monitor` polls every 0.5 seconds using a Streamlit fragment. Only the current request's result is committed to the game. The worker thread does not mutate Streamlit state.

The 300-second timer starts before lock acquisition, so waiting and initialization consume the same budget. Cancellation or timeout can kill the assigned child. Invalid pipe data and startup errors discard failed workers. The next request can start another process. `classify` uses exception text for quota, network, timeout or generic failure. Cancellation has a separate status. The UI offers a manual retry or a pause into RAG Demo. An `atexit` handler closes the worker.

### 4. Game Master and retrieval

**Implementation:** [puzzle_generator.py](../src/puzzle_generator.py) (`llm`, `room_settings`, `prompt`, `generate_room`, `validate_sources`), [retriever.py](../src/retriever.py) and [schemas.py](../src/schemas.py).

| Contract | Behavior |
| --- | --- |
| Model | `ChatGoogleGenerativeAI`, `gemini-3.1-flash-lite`, `thinking_level="low"`, `timeout=120`, `max_retries=1`. The SDK setting is separate from application retries. |
| Inputs | Topic, room number, optional focus labels. Search uses topic plus room-specific query terms. |
| Retrieval | `retrieve_documents` discards similarity scores. Request eight general results or five general plus three focused, deduplicated by chunk ID in the focused path. Empty retrieval raises an error. |
| Instructions | `room_settings` selects difficulty and task. The system message in `prompt` requires context-only questions, Egyptian Arabic prose, English technical terms and concepts, two hints and a continuous original excerpt. The human message carries the topic and retrieved context. |
| Output | `PydanticOutputParser` yields a typed room with an intro and exactly three puzzles. Room 1 uses four distinct choices, Room 2 four distinct steps with a permutation, Room 3 a scenario plus choices. |
| Validation | `validate_sources` looks up a retrieved ID and checks the nonempty excerpt as a whitespace-normalized substring. Schema or source failure triggers one correction with the same documents and feedback. A second failure propagates. Transport failures follow the worker error path. |
| State | The worker reuses the imported client and `@cache` vector store. The prompt receives focus labels and retrieved passages, while the full history remains in the local orchestration path. |

### 5. Post-report tutor and optional Gemini router

**Implementation:** [report_agent.py](../frontend/report_agent.py) and `app.act`. The component sends `tutor` only from the report interface. The server checks completion, cleared feedback and a trimmed length of 1–600 characters.

- **State and input.** `play(game)` supplies the current view. `game["conversation_history"]` stores user and assistant turns. `current_attempts` can recover wrong answers from the owning completed session. `missed_details` requires an unambiguous match. `ARCHIVE` names the fixed December 2026 JSON/Markdown pair used for fallback or an explicit archived query.
- **Report route.** `respond` builds score summaries from recorded values, rooms, missed items and memory. Explicit number-only questions can bypass the breakdown. The breakdown can include recorded correct answers. Study-plan and advice patterns are declined.
- **Topic route.** `rows`, `flatten` and `materials` collect local chunks, Demo rooms and archived puzzles. `respond` adds report records. `normalize`, `terms`, `rank` and `retrieve` perform bilingual lexical matching, numbered lookup and joins by source ID or concept. Follow-ups search up to 12 recent turns for focus or topic. This path reads JSON directly and does not query FAISS.
- **Optional routing.** For eligible matches, `route` imports the Game Master client in the Streamlit process. Its inline system message asks for one existing key or NONE. Up to six candidate records with truncated fields, the question and the last six turns may go to Gemini. The key is checked against candidates. A missing key, rejected selection or exception preserves local lookup. The exception class can appear in the badge.
- **Output and limits.** `extracts` and `respond` select local sentences, deduplicate normalized lines and restrict answer-key formatting to explicit requests in the topic path. Missing results get an absence message. The returned dictionary includes content, role, focus, source, engine and error. `cinema.js::report` escapes text and displays the source badge. The badge identifies routing, not generated prose. Keyword filters and excerpt selection are heuristic.

### 6. Retrieval evaluation judge

[retrieval_evaluation.py](../src/retrieval_evaluation.py) runs its evaluation at module scope. It loads its own E5/FAISS objects and a separate `ChatGoogleGenerativeAI(model="gemini-3.8-flash")`. The inline prompt inside the five-query loop treats passages as data, excludes outside knowledge and asks for relevant ranks. `JudgeResult` defines structured output via JSON schema.

The script requires four results and validates that returned ranks are within 1–4. It aggregates hit, precision and reciprocal rank in local lists and prints Hit Rate@4, Precision@4 and MRR. No custom retry, timeout or persisted judge memory is configured there. Invalid counts or ranks raise errors. This is a model-based relevance estimate, separate from room validation.

### 7. Mission audit and optional delivery

[run_audit.py](../tools/mission_audit_agent/run_audit.py) is a deterministic standard-library CLI. There is no model or system prompt. `main` accepts a path or chooses the lexically last root `live-rag-*.json`. `audit` uses history and nested or flat report fields to derive totals, error distribution, room ranking and memory. `chunk_ids` checks local ID presence only. Missing references are Unverified.

`render` escapes HTML. `save` replaces files via temporary files in the output directory. The CLI saves JSON and HTML before `dispatch`. A local SQLite table keys sessions by `session_id`, then `start`, then a canonical JSON digest. The filename uses a digest of this identity.

| State | Delivery behavior |
| --- | --- |
| `local` | Default, no email. Missing settings or pre-send connectivity failure leave delivery retryable. |
| `pending` | A committed reservation prevents concurrent sends. Ambiguous delivery or interruption needs manual reconciliation. |
| `sent` | SMTP accepted the message. Subsequent runs skip delivery while the ledger persists. |

Only `--send` enables email. Port 465 uses implicit TLS, other ports use STARTTLS, with a 12-second connection timeout. SMTP acceptance does not establish inbox delivery. See [environment variables](../README.md#stack-and-configuration).

## Data tools and external boundaries

| Files | Integration and artifacts |
| --- | --- |
| `src/youtube_data_loader.py`, `src/microsoft_data_loader.py` | LangChain YoutubeLoader requests Arabic then English captions. Requests fetches Microsoft Markdown from GitHub with a 30-second timeout. Both loaders reuse existing local files. |
| `src/preprocessing.py`, `src/chunking.py` | Clean the two input types, retain metadata and split recursively at 1,000 characters with 200 overlap. Chunk IDs depend on the resulting collection. |
| `src/embeddings.py`, `src/vector_store.py` | Sentence Transformers loads `intfloat/multilingual-e5-small`. Encode normalized passages with a passage prefix. NumPy shape must be one 384-dimensional vector per chunk. FAISS stores texts and metadata locally. |
| `src/retriever.py`, `src/retrieval_evaluation.py` | Use normalized E5 query embeddings with a query prefix. Both enable `allow_dangerous_deserialization=True`. Only open trusted indexes. |
| `frontend/live_room.py`, `tools/mission_audit_agent/run_audit.py` | Fixed Python subprocess and JSON pipes for Live. Local files, SQLite and optional SMTP for audit. No general shell or code executor is exposed to the model. |

No runtime MCP server, n8n webhook, agent message broker or shared database between the app and auditor was found. The local `.agents/skills/` files are development guidance. Several ingestion and evaluation scripts execute at import time. Keep them out of request handlers.

## How to add a new agent or tool

1. **Choose the caller.** Use a helper in `frontend/` for an interactive role, a function in `src/` for reusable domain logic, or a separate `tools/<name>/` CLI for offline processing. There is no registration API.
2. **Define the contract.** Specify input fields, output type and the data allowed to leave the machine. For generated rooms, extend `schemas.py`, `ROOM_TYPES` and `room_settings` together. A fourth room would also require changing fixed progress, scoring and UI assumptions.
3. **Wire the handoff.** For component events, add a handler in `cinema.js`, validate it in `app.act` and expose only the intended view fields in `play`. Keep per-game state under the game dictionary. For long work, follow the worker pattern with a deadline, explicit cancellation and a validated response.
4. **Bound and test the role.** Keep instructions by the invocation. Validate generated output against local records. Mock external calls as in `tests/test_generation_offline.py`. Exercise missing data, malformed responses, retries, stale events and session isolation. Document any new configuration and side effects.

## Assumptions / Needs Verification

- Confirm model availability and SDK retry semantics in the deployed environment. The code configures identifiers and timeouts. It cannot guarantee provider access or latency.
- The worker lock serializes Live requests. Concurrent-session capacity and cancellation under load need measurement. Tutor routing is synchronous and outside the worker deadline.
- Evidence containment proves excerpt presence only. Rebuilding can change IDs. The bundled metadata cannot reproduce full-text validation or guarantee that a source logically supports a puzzle.
- Confirm which lecture belongs in the RAG summary. The loader annotations and `app.summary` disagree. The recorded evaluation and current UI also have different data shapes. Verify any new export against the CLI history contract.
