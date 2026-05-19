# Meeting Intelligence System
**University Intelligent Agents Course — Project Document**
**Date:** 2026-04-18 | **Stack:** Python · Faster-Whisper · spaCy · SQLite · FastAPI · Streamlit

---

## 1. What We're Building

A fully offline, local multi-agent system that processes meeting audio and extracts structured intelligence: transcripts, speaker turns, entities, action items, risks, and summaries. No cloud APIs. No internet after initial setup. Runs entirely on the user's machine.

Two input modes feed one shared pipeline:
- **Recorded mode** (Phase 1): upload a `.wav`, `.mp3`, or `.m4a` file
- **Live mic mode** (Phase 2): stream from microphone in real time

---

## 2. The Eight Agents

Each agent follows the same contract: receive a `session` dict, do its work, write new keys into the session, return the updated session. Data flows forward. Agents never communicate backwards.

| # | Agent | Responsibility |
|---|-------|---------------|
| 1 | **Input Agent** | Validate and save uploaded audio file |
| 2 | **Transcription Agent** | Convert audio to text + timestamps (Faster-Whisper) |
| 3 | **Perception Agent** | Extract entities, topics, speaker turns, sentiment (spaCy) |
| 4 | **Memory Agent** | Persist session data to SQLite |
| 5 | **Context Agent** | Retrieve relevant past meetings from SQLite |
| 6 | **Reasoning Agent** | Synthesize insights: decisions, action items, risks |
| 7 | **Decision Agent** | Decide which output formats to generate |
| 8 | **Output Agent** | Format and write final outputs + update database |

---

## 3. Agent Interface Contract

Every agent is a single Python function:

```python
def run(session: dict) -> dict:
    # reads from session
    # does its work
    # writes new keys into session
    # returns the updated session
```

### Shared Session Object

```python
MeetingSession = {
    "session_id": "uuid-string",
    "audio_path": "/data/audio/{session_id}/original.wav",
    "duration_s": 0.0,
    "raw_transcript": "",
    "segments": [],           # [{start, end, text}]
    "entities": [],           # [{text, label, frequency, context}]
    "topics": [],             # [str]
    "sentiment": {},          # {overall, per_segment}
    "speaker_turns": [],      # [{speaker_id, start, end, text}]
    "meeting_id": None,       # SQLite PK after Memory Agent writes
    "context_window": [],     # past meeting references
    "insights": {},           # decisions, action_items, risks, questions
    "decision_manifest": {},  # what to generate
    "outputs": {}             # final formatted outputs + file paths
}
```

### Per-Agent Input → Output

**Input Agent**
- Reads: uploaded file + session_id
- Writes: `audio_path`, `duration_s`, `file_format`
- Side effect: saves file to `/data/audio/{session_id}/`

**Transcription Agent**
- Reads: `audio_path`
- Writes: `raw_transcript` (str), `segments` (list of `{start, end, text}`)

**Perception Agent**
- Reads: `raw_transcript`, `segments`
- Writes: `entities`, `topics`, `sentiment`, `speaker_turns`

**Memory Agent**
- Reads: full session after Perception
- Writes: `meeting_id` (SQLite integer PK)
- Side effect: inserts rows into meetings, transcripts, entities, speakers tables

**Context Agent**
- Reads: `entities`, `topics`, `meeting_id`
- Writes: `context_window` (list of past meeting summaries sharing entities/topics)

**Reasoning Agent**
- Reads: `raw_transcript`, `entities`, `context_window`
- Writes: `insights` = `{key_decisions, action_items, risks, open_questions, dominant_topics}`

**Decision Agent**
- Reads: `insights` + session metadata
- Writes: `decision_manifest` = `{generate_summary, generate_actions, generate_risks, ...}`

**Output Agent**
- Reads: `insights`, `decision_manifest`
- Writes: `outputs` = `{summary_md, actions_json, file_paths}`
- Side effect: writes files to `/data/outputs/{session_id}/`, updates `summaries` table

---

## 4. Data Flow

```
[User uploads audio via Streamlit]
        |
        v
[FastAPI POST /meetings/process]
        |
        v
[Input Agent]        → saves file, validates format
        |
        v
[Transcription Agent] → Faster-Whisper (offline), text + timestamps
        |
        v
[Perception Agent]   → spaCy NER, topics, sentiment, speaker turn heuristic
        |
        v
[Memory Agent]       → writes to SQLite (meeting + transcript + entities + speakers)
        |
        v
[Context Agent]      → queries SQLite for related past meetings
        |
        v
[Reasoning Agent]    → rule-based extraction: action items, risks, decisions
        |
        v
[Decision Agent]     → decides which outputs to generate
        |
        v
[Output Agent]       → formats Markdown + JSON, saves files, updates summaries table
        |
        v
[FastAPI returns structured JSON to Streamlit]
        |
        v
[Streamlit renders: transcript · summary · action items · export]
```

---

## 5. SQLite Schema

Six tables. All relationships are explicit foreign keys. Written in raw `sqlite3` — no ORM.

```sql
CREATE TABLE meetings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  TEXT UNIQUE NOT NULL,
    title       TEXT,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    duration_s  REAL,
    language    TEXT DEFAULT 'en',
    audio_path  TEXT,
    status      TEXT DEFAULT 'processing'   -- processing | complete | failed
);

CREATE TABLE transcripts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    meeting_id  INTEGER NOT NULL REFERENCES meetings(id),
    raw_text    TEXT NOT NULL,
    segments    TEXT NOT NULL,              -- JSON string
    word_count  INTEGER,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE speakers (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    meeting_id  INTEGER NOT NULL REFERENCES meetings(id),
    label       TEXT NOT NULL,             -- "Speaker 1", "Speaker 2", etc.
    turn_count  INTEGER DEFAULT 0,
    word_count  INTEGER DEFAULT 0
);

CREATE TABLE entities (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    meeting_id  INTEGER NOT NULL REFERENCES meetings(id),
    text        TEXT NOT NULL,
    label       TEXT NOT NULL,             -- PERSON, ORG, DATE, GPE, etc.
    frequency   INTEGER DEFAULT 1,
    context     TEXT
);

CREATE TABLE action_items (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    meeting_id   INTEGER NOT NULL REFERENCES meetings(id),
    description  TEXT NOT NULL,
    assignee     TEXT,
    deadline     TEXT,
    status       TEXT DEFAULT 'open',      -- open | done
    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE summaries (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    meeting_id   INTEGER NOT NULL REFERENCES meetings(id),
    summary_md   TEXT NOT NULL,
    key_topics   TEXT,                     -- JSON array string
    risks        TEXT,                     -- JSON array string
    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Performance indexes for Context Agent queries
CREATE INDEX idx_entities_text ON entities(text);
CREATE INDEX idx_meetings_created ON meetings(created_at);
```

---

## 6. FastAPI Endpoints

```
POST   /meetings/process             Upload audio → run full pipeline → return results
GET    /meetings                     List past meetings (limit, offset)
GET    /meetings/{session_id}        Full meeting record
GET    /meetings/{session_id}/transcript   Raw text + segments
GET    /meetings/{session_id}/actions      Action items list
GET    /meetings/{session_id}/export       File download (format=markdown|json|txt)
GET    /health                       Confirm offline models loaded
```

The POST endpoint stays thin — it validates the upload, calls `core/pipeline.run_pipeline(session)`, and returns the result. All orchestration logic lives in `pipeline.py`.

---

## 7. Directory Structure

```
meeting-intelligence/
│
├── agents/
│   ├── __init__.py
│   ├── input_agent.py
│   ├── transcription_agent.py
│   ├── perception_agent.py
│   ├── memory_agent.py
│   ├── context_agent.py
│   ├── reasoning_agent.py
│   ├── decision_agent.py
│   └── output_agent.py
│
├── core/
│   ├── __init__.py
│   ├── pipeline.py        # chains all 8 agents in sequence
│   ├── session.py         # new_session() factory
│   └── database.py        # SQLite connection, schema, query helpers
│
├── api/
│   ├── __init__.py
│   ├── main.py            # FastAPI app + routes
│   └── models.py          # Pydantic response models
│
├── frontend/
│   ├── app.py             # Streamlit UI
│   └── components/
│       ├── upload.py
│       ├── results.py
│       └── history.py
│
├── data/
│   ├── audio/             # {session_id}/original.{ext}
│   ├── outputs/           # {session_id}/summary.md, actions.json
│   └── meeting_intelligence.db
│
├── models/
│   ├── whisper/           # Faster-Whisper weights (downloaded once)
│   └── spacy/             # en_core_web_sm (downloaded once)
│
├── tests/
│   ├── test_agents.py
│   ├── test_pipeline.py
│   └── sample_audio/
│
├── PROJECT.md             ← this file
├── README.md
├── requirements.txt
├── .env
└── run.sh
```

---

## 8. Tech Stack

| Purpose | Library | Notes |
|---------|---------|-------|
| Transcription | `faster-whisper` | Use `base` model + `compute_type="int8"` for CPU |
| NLP / NER | `spacy` + `en_core_web_sm` | Download once, works offline |
| Database | `sqlite3` (stdlib) | No ORM — more transparent |
| Backend | `fastapi` + `uvicorn` | Thin API layer |
| Frontend | `streamlit` | Separate process, calls FastAPI over HTTP |
| Audio I/O | `pydub` + `librosa` | For duration, format conversion |
| Live mic (Phase 2) | `sounddevice` | Not needed until Phase 2 |

---

## 9. Environment Variables (`.env`)

```
WHISPER_MODEL_SIZE=base         # tiny | base | small
WHISPER_DEVICE=cpu              # cpu | cuda
AUDIO_DIR=data/audio
OUTPUT_DIR=data/outputs
DB_PATH=data/meeting_intelligence.db
SPACY_MODEL=en_core_web_sm
API_PORT=8000
STREAMLIT_PORT=8501
```

---

## 10. Phase 1 Build Plan

Build in this exact order. Each step produces something runnable before moving on.

### Step 1 — Scaffold + Database
- Create directory structure
- Write `core/database.py`: connection factory + `create_schema()`
- Write `core/session.py`: `new_session(session_id)` returning clean dict
- Verify: `python core/database.py` creates `meeting_intelligence.db` with all 6 tables

### Step 2 — Input Agent + FastAPI skeleton
- Write `agents/input_agent.py`: validate extension, save file, return `audio_path` + `duration_s`
- Write `api/main.py`: single `POST /meetings/process` that accepts file upload + calls Input Agent
- Verify: `curl -X POST -F "file=@test.wav" http://localhost:8000/meetings/process` returns session dict

### Step 3 — Transcription Agent
- Write `agents/transcription_agent.py`
- Download Whisper `base` model to `models/whisper/`
- Set `compute_type="int8"` for CPU performance
- Verify: 1-minute test audio → `raw_transcript` + `segments` populated

### Step 4 — Perception Agent
- Write `agents/perception_agent.py`
- Download spaCy model: `python -m spacy download en_core_web_sm`
- NER with `doc.ents`, noun chunks for topics, segment-gap heuristic for speaker turns
- Verify: entities list + topics list + speaker_turns list populated

### Step 5 — Memory Agent
- Write `agents/memory_agent.py`
- Insert into: meetings, transcripts, entities, speakers tables
- Verify: rows exist in DB after pipeline run (use DB Browser for SQLite to inspect)

### Step 6 — Context Agent
- Write `agents/context_agent.py`
- Query: find past `meeting_id`s sharing entity text with current session
- Handle gracefully: empty context_window on first meeting ever

### Step 7 — Reasoning Agent
- Write `agents/reasoning_agent.py` — most logic-heavy
- Action items: sentences with modal verbs ("will", "should", "need to") + PERSON entity nearby
- Risks: negative sentiment sentences + keywords ("problem", "delay", "block", "concern")
- Decisions: sentences with "decided", "agreed", "confirmed", "going with"
- Verify: insights dict has key_decisions, action_items, risks lists

### Step 8 — Decision + Output Agents
- Write `agents/decision_agent.py`: conditional logic on insights
- Write `agents/output_agent.py`: format to Markdown + save file + write summaries table
- Verify: `data/outputs/{session_id}/summary.md` exists after pipeline run

### Step 9 — Wire the Pipeline
- Write `core/pipeline.py`: import all 8 agents, call sequentially, return final session
- Update FastAPI POST endpoint to call `run_pipeline()` and return structured JSON
- Verify: full end-to-end — upload audio → receive JSON with summary + action_items

### Step 10 — Streamlit UI
- Write `frontend/app.py`
- File uploader → POST to FastAPI → display results
- Three sections: Transcript (expandable), Summary (main panel), Action Items (table)
- History sidebar: GET /meetings → list past meetings, click to reload
- Verify: complete working UI

---

## 11. Phase 2 Preview (Not Built Yet)

Live mic mode will add:
- `sounddevice` streaming to a temp audio buffer
- Transcription Agent processes audio chunks in a loop
- Streamlit shows live transcript updating in real time
- Same pipeline runs at end of session

Architecture change: Input Agent switches from file path to audio buffer. Everything downstream is unchanged.

---

## 12. Key Design Decisions

**Shared dict over message broker.** A Python dict passed through function calls is visible, debuggable, and matches how students think about data flow. A Kafka/Redis bus would hide the architecture behind infrastructure.

**Rule-based Reasoning Agent, no local LLM.** spaCy pattern matching is instant, offline, deterministic, and transparent. Adding Ollama would require 8GB+ of model weights and 30s inference. For a course project, demonstrating intelligence through rules + structured extraction is more educational.

**Memory Agent writes before Context Agent reads.** Current meeting is persisted first so Context Agent can reference it in future sessions. First meeting returns empty context — always handle that case.

**FastAPI + Streamlit as separate processes.** Separation of concerns. Streamlit calls FastAPI over HTTP even locally. Phase 2 could swap the frontend without touching the backend.

**Whisper model size is configurable.** `tiny` is fastest, `base` is the default, `small` is better accuracy. Set via `.env` — no code change needed.
