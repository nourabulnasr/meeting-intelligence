# Meeting Intelligence System — Technical Documentation

**Project:** Meeting Intelligence System
**Purpose:** Offline meeting processor — audio to structured intelligence
**Stack:** Python 3.11, FastAPI, faster-whisper, spaCy, SQLite, React/Vite (TypeScript), motion/react
**Architecture:** 9-agent sequential pipeline, session-dict state machine
**Constraint:** Fully local — no external AI APIs, no network calls for inference

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Repository Structure](#2-repository-structure)
3. [The Session Dict — Central State Object](#3-the-session-dict--central-state-object)
4. [Pipeline Orchestrator — core/pipeline.py](#4-pipeline-orchestrator--corepipelinepy)
5. [Agent 1 — Input Agent](#5-agent-1--input-agent)
6. [Agent 2 — Transcription Agent](#6-agent-2--transcription-agent)
7. [Agent 3 — Perception Agent](#7-agent-3--perception-agent)
8. [Agent 4 — Memory Agent](#8-agent-4--memory-agent)
9. [Agent 5 — Context Agent](#9-agent-5--context-agent)
10. [Agent 6 — Reasoning Agent](#10-agent-6--reasoning-agent)
11. [Agent 7 — Decision Agent](#11-agent-7--decision-agent)
12. [Agent 8 — Output Agent](#12-agent-8--output-agent)
13. [Agent 9 — Evaluation Agent](#13-agent-9--evaluation-agent)
14. [Database Layer — core/database.py](#14-database-layer--coredatabasepy)
15. [API Layer — api/main.py](#15-api-layer--apimainpy)
16. [Live Recording System — api/live.py + agents/mic_agent.py](#16-live-recording-system)
17. [Frontend — React/Vite](#17-frontend--reactvite)
18. [How It All Connects — End-to-End Data Flow](#18-how-it-all-connects--end-to-end-data-flow)
19. [Design Decisions and Trade-offs](#19-design-decisions-and-trade-offs)
20. [Known Limitations and Failure Modes](#20-known-limitations-and-failure-modes)
21. [Environment Configuration](#21-environment-configuration)

---

## 1. System Overview

Meeting Intelligence is a self-contained, offline-first system. A user supplies audio — either by uploading a file or recording live from a microphone — and the system returns structured intelligence about the meeting: who said what, what was decided, what tasks were assigned, what risks were raised, and what questions remain open. All inference runs locally on the machine that hosts the server. There is no call to any cloud API during processing.

The system is built around a single design constraint: every piece of information produced by the pipeline must be traceable to a specific rule or model output, not a black-box LLM response. This means all entity extraction comes from spaCy's statistical NER, all action-item detection comes from modal-verb pattern matching against known PERSON entities, and all risk detection comes from keyword matching with quality filters. The trade-off is that the system is transparent and deterministic but weaker on linguistic nuance than an LLM would be.

The pipeline runs synchronously inside a single HTTP request. The client uploads audio, the server processes it through all nine agents in sequence, and returns the complete result when the last agent finishes. There is no job queue, no async task worker, and no streaming progress from the server side.

---

## 2. Repository Structure

```
meeting-intelligence/
├── core/
│   ├── pipeline.py        # Imports all 9 agents; run_pipeline() calls them in order
│   ├── session.py         # new_session() factory — the canonical dict schema
│   └── database.py        # SQLite schema, migrations, all CRUD helpers
│
├── agents/
│   ├── input_agent.py         # Agent 1: file validation, save, duration probe
│   ├── transcription_agent.py # Agent 2: faster-whisper, singleton model, segment output
│   ├── perception_agent.py    # Agent 3: spaCy NER, noun-chunk topics, keyword sentiment, speaker gap heuristic
│   ├── memory_agent.py        # Agent 4: title generation, insert_full_session()
│   ├── context_agent.py       # Agent 5: entity-based past-meeting lookup
│   ├── reasoning_agent.py     # Agent 6: modal verb / keyword extraction, priority scoring
│   ├── decision_agent.py      # Agent 7: meeting type, urgency, decision manifest
│   ├── output_agent.py        # Agent 8: markdown + JSON build, file write, insert_full_output()
│   ├── evaluation_agent.py    # Agent 9: ground truth Jaccard matching, precision/recall/F1
│   └── mic_agent.py           # Live mic capture via sounddevice; session-keyed state dict
│
├── api/
│   ├── main.py            # FastAPI app, CORS, all REST endpoints, lifespan schema creation
│   └── live.py            # APIRouter for /live/* ; partial transcription daemon thread
│
└── ui/src/
    ├── App.tsx            # Root layout: sidebar + header + AnimatePresence view switcher
    ├── api.ts             # Typed fetch wrappers for every backend endpoint
    ├── types.ts           # TypeScript interfaces mirroring the Python session dict
    └── components/
        ├── DropZone.tsx
        ├── PipelineProgress.tsx
        ├── MeetingResults.tsx      # Tabbed view: Summary / Transcript / Intelligence / Evaluation
        ├── TranscriptView.tsx
        ├── ActionItemsTable.tsx
        ├── EntitiesGrid.tsx
        ├── EvaluationPanel.tsx
        ├── LiveRecording.tsx
        └── Sidebar.tsx
```

---

## 3. The Session Dict — Central State Object

`core/session.py` defines `new_session(session_id: str) -> dict`. This dict is the single shared state object that every agent reads from and writes to. It is not a dataclass, not a Pydantic model — it is a plain Python dict, which allows any agent to add new keys without modifying a shared schema file.

The function creates the dict with all keys pre-populated to their zero-values so that downstream agents can always assume a key exists:

```python
def new_session(session_id: str = None) -> dict:
    return {
        "session_id": session_id or str(uuid.uuid4()),
        "audio_path": None,
        "duration_s": 0.0,
        "file_format": None,
        "language": "en",
        "raw_transcript": "",
        "segments": [],
        "entities": [],
        "topics": [],
        "sentiment": {},
        "speaker_turns": [],
        "meeting_id": None,
        "context_window": [],
        "insights": {
            "key_decisions": [],
            "action_items": [],
            "risks": [],
            "open_questions": [],
            "dominant_topics": [],
        },
        "decision_manifest": {},
        "outputs": {},
        "evaluation": {},
    }
```

**Key design points:**

- `session_id` is a UUID4 string, generated in `pipeline.py` before agents are called. It propagates into the database as the unique key for every meeting, and into the filesystem as the directory name for audio and output files.
- `duration_s` starts at `0.0`. Agent 1 tries to fill it; if it fails (e.g. no ffmpeg for non-WAV formats), Agent 2 fills it from `info.duration` returned by faster-whisper.
- `language` defaults to `"en"`. Agent 2 overwrites it with the detected language. Agent 3 reads it to gate all NLP processing.
- `meeting_id` starts as `None`. Agent 4 fills it with the SQLite `lastrowid` after the `INSERT INTO meetings`. Every subsequent agent that writes to the DB uses this value.
- `insights` is a nested dict whose sub-keys are all populated by Agent 6. Agent 7 reads from it. Agent 8 reads from it. Agent 9 compares it against ground truth.
- `decision_manifest` starts as `{}` and is fully written by Agent 7. Agent 8 reads every key from it to decide what sections to include in the summary.
- `outputs` starts as `{}` and is written by Agent 8 to carry the generated `summary_md`, the `actions_json` list, and the `file_paths` dict back to the API handler.

The session dict is passed by reference through each `agent.run(session)` call and returned. Each agent mutates the dict in place and also returns it, so the call chain in `pipeline.py` reads naturally as a linear transformation.

---

## 4. Pipeline Orchestrator — core/pipeline.py

```python
def run_pipeline(file_bytes: bytes, filename: str) -> dict:
    session = new_session(str(uuid.uuid4()))
    session = input_agent.run(session, file_bytes, filename)
    session = transcription_agent.run(session)
    session = perception_agent.run(session)
    session = memory_agent.run(session)
    session = context_agent.run(session)
    session = reasoning_agent.run(session)
    session = decision_agent.run(session)
    session = output_agent.run(session)
    session = evaluation_agent.run(session)
    return session
```

This is the entire orchestrator. It has no retry logic, no branching, no conditional skips. Every meeting goes through all nine agents in the same order. If any agent raises an uncaught exception, it propagates up through `run_pipeline()` to the FastAPI handler, which returns a 500 response. The session dict at that point is lost — there is no partial-save or rollback mechanism.

The pipeline runs on the FastAPI event loop thread, which means it blocks the HTTP worker for the full duration of transcription and analysis. For long meetings this is a meaningful latency: Whisper `base` on CPU processes roughly 1x to 4x real-time depending on hardware and audio complexity.

---

## 5. Agent 1 — Input Agent

**File:** `agents/input_agent.py`
**Inputs from session:** `session["session_id"]`
**Writes to session:** `audio_path`, `file_format`, `duration_s`

```python
AUDIO_DIR = os.getenv("AUDIO_DIR", "data/audio")
ALLOWED_EXTENSIONS = {".wav", ".mp3", ".m4a", ".mp4", ".ogg", ".flac"}
```

**Validation:** The agent extracts the file extension with `Path(filename).suffix.lower()` and checks membership in `ALLOWED_EXTENSIONS`. Any other extension raises `ValueError`, which the FastAPI handler converts to HTTP 422.

**File save:** The audio bytes are written to `data/audio/{session_id}/original{ext}`. The parent directory is created with `mkdir(parents=True, exist_ok=True)`. Using the `session_id` as a directory name means each meeting's audio is isolated, and the path is deterministic from the session ID.

**Duration probe — `_get_duration(path, ext)`:**

Two strategies are tried in order:

1. For `.wav` specifically: open with Python's standard library `wave` module, read frame count and sample rate, compute `frames / float(rate)`. Always available without external dependencies.

2. For all other formats: import `pydub.AudioSegment` and call `from_file()`. Pydub delegates to ffmpeg. If ffmpeg is not installed, the import succeeds but `from_file()` raises. The `except Exception` block catches this silently and returns `0.0`.

When the agent returns `0.0`, the Transcription Agent fills the real duration from `info.duration` returned by faster-whisper. This two-stage fallback means the system works without ffmpeg as long as WAV files are used, and works correctly with ffmpeg for all other formats.

---

## 6. Agent 2 — Transcription Agent

**File:** `agents/transcription_agent.py`
**Inputs from session:** `audio_path`, `duration_s`
**Writes to session:** `raw_transcript`, `segments`, `language`, `duration_s` (if still 0.0)

```python
WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL_SIZE", "base")
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")
MODELS_DIR = str(Path("models/whisper").resolve())
```

**Model singleton:** The module-level `_model = None` is populated on first call to `_load_model()`. The model is loaded from disk exactly once per process lifetime and reused for every subsequent request. Loading Whisper base from disk takes 1–3 seconds; subsequent calls to `model.transcribe()` do not pay this cost.

```python
_model = WhisperModel(
    WHISPER_MODEL_SIZE,
    device=WHISPER_DEVICE,
    compute_type="int8",       # CTranslate2 INT8 quantization
    download_root=MODELS_DIR,
)
```

**Transcription call:**
```python
segments_iter, info = model.transcribe(
    audio_path,
    beam_size=5,
    language=None,    # auto-detect
    vad_filter=True,  # silence skipping
)
```

`language=None` tells Whisper to detect the language from the first 30 seconds of audio. The detected language is stored in `info.language` as a two-letter code (`"en"`, `"ar"`, etc.). `vad_filter=True` activates faster-whisper's built-in Voice Activity Detection — segments where no speech is detected are skipped entirely, reducing hallucination artifacts on long silences.

**Segment materialisation:** `model.transcribe()` returns a lazy iterator. The agent materialises it fully:

```python
for seg in segments_iter:
    segments.append({
        "start": round(seg.start, 2),
        "end":   round(seg.end, 2),
        "text":  seg.text.strip(),
    })
    text_parts.append(seg.text.strip())

raw_transcript = " ".join(text_parts)
```

**Duration fallback:**
```python
if session["duration_s"] == 0.0:
    session["duration_s"] = round(info.duration, 2)
```

---

## 7. Agent 3 — Perception Agent

**File:** `agents/perception_agent.py`
**Inputs from session:** `language`, `raw_transcript`, `segments`
**Writes to session:** `speaker_turns`, `entities`, `topics`, `sentiment`

This is the most algorithmically complex agent. It contains four independent sub-tasks: speaker turn detection, NER, topic extraction, and sentiment scoring.

### Language Gate

```python
session["speaker_turns"] = _detect_speaker_turns(segments)

if language != "en":
    session["entities"] = []
    session["topics"] = []
    session["sentiment"] = {
        "overall": "neutral",
        "per_segment": [],
        "note": f"NER and sentiment analysis are English-only. Detected language: {language}.",
    }
    return session
```

Speaker turn detection runs before the language check because it operates on timing data alone — it is language-independent. If the language is anything other than `"en"`, the agent returns early with a note communicating the limitation.

### spaCy Model Singleton

```python
SPACY_MODEL = os.getenv("SPACY_MODEL", "en_core_web_sm")
_nlp = None

def _load_nlp():
    global _nlp
    if _nlp is None:
        import spacy
        _nlp = spacy.load(SPACY_MODEL)
    return _nlp
```

`en_core_web_sm` is a 12 MB pipeline that includes a tokeniser, POS tagger, dependency parser, and NER component. The full `raw_transcript` string is passed to `nlp(raw_transcript)` in one call, producing a spaCy `Doc` object shared by all three English sub-tasks.

### Named Entity Recognition — `_extract_entities(doc)`

```python
counter = Counter()
context_map = {}

for ent in doc.ents:
    key = (ent.text.strip(), ent.label_)
    counter[key] += 1
    if key not in context_map:
        context_map[key] = ent.sent.text.strip()
```

Each entity is keyed by its exact surface text and its label (e.g. `("Sarah", "PERSON")`, `("Q3", "DATE")`). The Counter counts occurrences. The `context_map` stores the first sentence in which the entity appeared. Results are sorted by `counter.most_common()` — most frequently mentioned entities come first.

spaCy label set for `en_core_web_sm` includes: PERSON, ORG, GPE, LOC, DATE, TIME, MONEY, PERCENT, CARDINAL, ORDINAL, PRODUCT, EVENT, WORK\_OF\_ART, LAW, LANGUAGE, FAC, NORP, QUANTITY.

### Topic Extraction — `_extract_topics(doc)`

Topics are noun chunks representing what the meeting is about conceptually, not proper nouns:

```python
_NON_TOPIC_LABELS = {"PERSON", "DATE", "TIME", "MONEY", "PERCENT", "CARDINAL", "ORDINAL", "GPE"}

entity_texts = {
    ent.text.strip().lower()
    for ent in doc.ents
    if ent.label_ in _NON_TOPIC_LABELS
}

for chunk in doc.noun_chunks:
    root = chunk.root
    if root.is_stop or root.is_punct or len(chunk.text.strip()) < 3:
        continue
    topic = chunk.text.strip().lower()
    if topic in entity_texts:
        continue
    counter[topic] += 1
```

Named entities of types like PERSON, DATE, MONEY are excluded. Chunks shorter than 3 characters are discarded. Top 10 by frequency are returned.

### Sentiment Scoring — `_extract_sentiment(doc, segments)`

```python
_POSITIVE_WORDS = {
    "good", "great", "excellent", "agree", "agreed", "approve", "approved",
    "done", "complete", "success", "confirm", "confirmed", "ready", "resolved",
    "progress", "achieved", "improved", "positive", "efficient", "effective",
}
_NEGATIVE_WORDS = {
    "risk", "delay", "block", "blocker", "problem", "issue", "concern",
    "fail", "failed", "error", "behind", "late", "miss", "missed",
    "difficult", "unclear", "stuck", "unable", "cancel", "cancelled",
    "reject", "rejected", "bad", "wrong", "critical", "urgent",
}
```

For each text, the function tokenises by splitting on whitespace and counts set intersections. `pos > neg` → `"positive"`, `neg > pos` → `"negative"`, tie → `"neutral"`. This is bag-of-words — it does not handle negation ("not good" scores positive).

### Speaker Turn Detection — `_detect_speaker_turns(segments)`

```python
SPEAKER_GAP_THRESHOLD = 1.5

current_speaker = 1
for i, seg in enumerate(segments):
    if i > 0:
        gap = seg["start"] - segments[i - 1]["end"]
        if gap >= SPEAKER_GAP_THRESHOLD:
            current_speaker += 1
    turns.append({
        "speaker_id": f"Speaker {current_speaker}",
        "start": seg["start"],
        "end": seg["end"],
        "text": seg["text"],
    })
```

There is no voice fingerprinting or real diarization. The speaker counter increments on any gap ≥ 1.5 seconds. This tends to over-segment: pauses within one speaker's speech register as a new speaker.

---

## 8. Agent 4 — Memory Agent

**File:** `agents/memory_agent.py`
**Inputs from session:** `session_id`, `duration_s`, `language`, `audio_path`, `raw_transcript`, `segments`, `speaker_turns`, `entities`
**Writes to session:** `meeting_id`

### Title Generation — `_generate_title(session)`

Priority order:

1. ORG/PRODUCT entity with highest frequency + first multi-word topic: `"{Anchor} — {Topic}"`
2. First topic with ≥2 words and ≥8 characters, title-cased
3. First topic (any length), title-cased
4. `"Meeting {session_id[:8].upper()}"` — last resort

### Database Write — `database.insert_full_session()`

One atomic transaction: INSERT into `meetings`, `transcripts`, `speakers`, `entities`. If any sub-table fails, the whole transaction rolls back. Returns the `meeting_id` (`lastrowid` from the meetings INSERT).

---

## 9. Agent 5 — Context Agent

**File:** `agents/context_agent.py`
**Inputs from session:** `meeting_id`, `entities`
**Writes to session:** `context_window`

### Short-Circuit

If no entities were extracted (non-English audio, or spaCy found nothing), `context_window = []` and the agent returns immediately.

### Batch Entity Query

```python
entity_texts = [e["text"] for e in entities]
related_rows = database.find_meetings_by_entities(entity_texts, exclude_meeting_id=meeting_id)
```

A single SQL query with `WHERE e.text IN (?, ?, ...)` over all entity texts simultaneously. This was an explicit optimisation over an earlier design that issued one query per entity. Filters to `status = 'complete'` meetings only.

### Deduplication and Summary Fetch

Multiple rows for the same meeting (one per shared entity) are collapsed into one entry. The summary is fetched once per related meeting, and the first 300 characters are stored as `summary_excerpt`. This excerpt is used by Agent 6's recurring-item detection — it provides the "past meeting vocabulary" that new action items are compared against.

---

## 10. Agent 6 — Reasoning Agent

**File:** `agents/reasoning_agent.py`
**Inputs from session:** `segments`, `entities`, `context_window`
**Writes to session:** `insights`

### Setup

```python
people = {e["text"].lower() for e in entities if e["label"] == "PERSON"}
dates = {e["text"].lower(): e["text"] for e in entities if e["label"] == "DATE"}
```

`people` is a set of lowercased person names. `dates` maps lowercased date text to original-case text. Both come from Agent 3's NER output.

### Sentence-Level Processing

Each segment is split into sentences:

```python
def _split_sentences(text: str) -> list[str]:
    parts = re.split(r'(?<=[.!?])\s+', text.strip())
    return [p for p in parts if len(p.strip()) > 5]
```

Splits on whitespace following sentence-ending characters. Fragments shorter than 5 characters are discarded.

### Action Item Detection

```python
if _has_any(s_lower, _ACTION_MODALS) and not _is_question(sentence) and assignee:
    priority = _score_priority(s_lower, assignee, deadline, context_window)
    action_items.append(...)
```

Three conditions must all be true:
1. Sentence contains a modal verb from `_ACTION_MODALS = {"will", "shall", "should", "must", "need", "needs", "going to", "have to"}`
2. Sentence does not end with `?`
3. A known PERSON entity is found in the sentence by `_find_assignee()`

**The hard constraint on assignee:** If spaCy fails to tag any tokens as PERSON entities, `people` is empty and no action items are extracted regardless of how many modal verbs appear.

### Priority Scoring — `_score_priority()`

| Condition | Points |
|---|---|
| Modal verb — `must`/`shall` | 3 |
| Modal verb — `will`/`going to`/`have to` | 2 |
| Modal verb — `should`/`need`/`needs` | 1 |
| Assignee present | +2 |
| Any deadline | +2 |
| Deadline in urgent terms (today/asap/tomorrow) | additional +2 |
| Deadline in near terms (this week/Monday–Friday) | additional +1 |
| `context_window` non-empty | +1 |
| Recurring flag | +1 |

Score capped at 10. Levels: `≥8` → critical, `≥6` → high, `≥4` → medium, else → low.

### Recurring Item Detection — `_flag_recurring()`

All context window summary excerpts concatenated into one string, tokenised, converted to a word set. For each action item, the fraction of its description words that appear in `past_words` is computed. If ≥50%, flagged `recurring=True` and priority score incremented by 1.

### Risk Detection

```python
if (_has_any(s_lower, _RISK_KEYWORDS)
        and len(sentence.split()) >= 8
        and (_has_any(s_lower, {"project", "deadline", "delivery", "sprint", "release",
                               "budget", "team", "client", "feature", "timeline",
                               "task", "milestone", "plan", "scope", "requirement"})
             or _has_any(s_lower, _RISK_KEYWORDS - {"challenge", "difficult", "issue", "concern"}))):
    risks.append(sentence.strip())
```

Three conditions:
1. Contains a risk keyword
2. Is at least 8 words long
3. Either contains a project-domain noun, OR contains a harder risk signal (anything from `_RISK_KEYWORDS` except the four softest words)

Results deduplicated and capped at 20.

### Decision and Question Detection

```python
_DECISION_KEYWORDS = {
    "decided", "agreed", "confirmed", "approved", "going with",
    "we will", "we'll", "chosen", "selected", "finalized",
}
_QUESTION_KEYWORDS = {"?", "unclear", "unknown", "need to check", "tbd", "to be decided"}
```

Decision: any sentence containing a decision keyword. Question: ends with `?` or contains a question keyword. Both checked via Python's `in` operator on the lowercased sentence string (correctly matches substrings and multi-word keywords).

---

## 11. Agent 7 — Decision Agent

**File:** `agents/decision_agent.py`
**Inputs from session:** `insights`, `duration_s`
**Writes to session:** `decision_manifest`

This agent does not extract new information. It classifies the meeting and builds boolean gates for Agent 8.

### Meeting Type Classification

```python
if risks >= 3:         return "risk-review"
if decisions >= 2:     return "decision-heavy"
if questions >= 3:     return "brainstorm"
if actions >= 3:       return "action-planning"
return "status-update"
```

Conditions evaluated in priority order — risks first. A meeting with 5 risks and 10 action items is classified as `"risk-review"`.

### Urgency Computation

```python
urgency_score = (risks * 2) + critical_actions
```

Each risk contributes 2 points; each critical-or-high action item contributes 1 point. Thresholds: `≥8` → critical, `≥4` → high, `≥2` → medium, else → low.

### Decision Manifest

```python
session["decision_manifest"] = {
    "generate_summary":           True,
    "generate_actions":           len(insights.get("action_items", [])) > 0,
    "generate_risks":             len(insights.get("risks", [])) > 0,
    "generate_decisions":         len(insights.get("key_decisions", [])) > 0,
    "generate_questions":         len(insights.get("open_questions", [])) > 0,
    "include_full_transcript":    False,   # always False — full transcript is in the Transcript tab
    "export_formats":             ["markdown", "json"],
    "meeting_type":               meeting_type,
    "urgency":                    {"score": urgency_score, "level": urgency_level},
}
```

---

## 12. Agent 8 — Output Agent

**File:** `agents/output_agent.py`
**Inputs from session:** `insights`, `decision_manifest`, `meeting_id`, `session_id`, `language`, `duration_s`, `raw_transcript`
**Writes to session:** `outputs`
**Side effects:** writes to SQLite (summaries, action_items, meetings.status); writes to filesystem

### Summary Construction — `_build_summary()`

The title is the first dominant topic, title-cased. If no topics: `"Meeting"`.

Header block (always present):
```
# {title}
**Date:** {now}  |  **Duration:** {duration_min} min  |  **Language:** {LANG}
**Type:** {meeting_type}  |  **Urgency:** {urgency_level.upper()}
```

Each subsequent section is guarded by its manifest flag. Action item formatting:

```python
_PRIORITY_LABELS = {
    "critical": "🔴 CRITICAL",
    "high":     "🟠 HIGH",
    "medium":   "🟡 MEDIUM",
    "low":      "🔵 LOW",
}

"- {badge} {description} — *{assignee}* (by {deadline}) ♻️ *recurring*"
```

Context reference note appended if `context_references > 0`. Full transcript is never included (`include_full_transcript` is always `False`).

### JSON Export — `_build_json_export()`

Includes full session data: `session_id`, `meeting_id`, `language`, `duration_s`, `transcript`, `entities`, `topics`, `sentiment`, `speaker_turns`, `insights`, `decision_manifest`. Written with `indent=2, ensure_ascii=False`.

### File Writes

```
data/outputs/{session_id}/summary.md
data/outputs/{session_id}/output.json
```

### Database Write — `insert_full_output()`

One atomic transaction: INSERT into `summaries`, bulk INSERT into `action_items`, UPDATE `meetings SET status='complete'`. The status update is the canonical signal that the pipeline finished successfully. Context queries and the meeting list both filter on `status = 'complete'`.

---

## 13. Agent 9 — Evaluation Agent

**File:** `agents/evaluation_agent.py`
**Inputs from session:** `raw_transcript`, `entities`, `insights`, `sentiment`
**Writes to session:** `evaluation`
**External dependency:** `data/ground_truth.json` (optional)

### Ground Truth Format

```json
{
  "cases": [
    {
      "id": "case-001",
      "description": "Sprint planning meeting with three action items",
      "transcript": "Alice will finish the login page by Friday...",
      "expected": {
        "entities": [{"text": "Alice", "label": "PERSON"}, ...],
        "action_items": [{"description": "Alice will finish the login page by Friday"}],
        "risks": ["..."],
        "key_decisions": ["..."],
        "sentiment": "positive"
      }
    }
  ]
}
```

If the file does not exist: `{"status": "skipped", "reason": "..."}`. If no case matches above the threshold: `{"status": "no_match", ...}`.

### Transcript Matching — Jaccard Similarity

```python
def _jaccard(text1: str, text2: str) -> float:
    t1 = set(text1.lower().split())
    t2 = set(text2.lower().split())
    return len(t1 & t2) / len(t1 | t2)
```

Word set intersection divided by union. Best match selected over all cases. If `best_score < MATCH_THRESHOLD (0.35)`: no evaluation.

### Perception Evaluation

Entity matching is exact: both text (lowercased) and label must match. `("alice", "PERSON")` matches `("alice", "PERSON")` but not `("alice", "ORG")`.

TP = `|pred_set ∩ exp_set|`; Precision = TP / |pred|; Recall = TP / |exp|; F1 = harmonic mean.

### Reasoning Evaluation — `_list_f1()`

Greedy one-to-one matching using Jaccard similarity ≥ 0.35 at the item level. More lenient than exact string match — accommodates paraphrase.

### Overall Score

Arithmetic mean of: entity F1, action items F1, risks F1, sentiment accuracy, and (if expected decisions exist) decisions F1.

---

## 14. Database Layer — core/database.py

### Schema

```sql
meetings     (id, session_id UNIQUE, title, created_at, duration_s, language, audio_path, status)
transcripts  (id, meeting_id FK, raw_text, segments JSON TEXT, word_count, created_at)
speakers     (id, meeting_id FK, label, turn_count, word_count)
entities     (id, meeting_id FK, text, label, frequency, context)
action_items (id, meeting_id FK, description, assignee, deadline,
              priority_score, priority_level, recurring INTEGER, status, created_at)
summaries    (id, meeting_id FK, summary_md, key_topics JSON TEXT, risks JSON TEXT, created_at)

Indexes: entities(text), meetings(created_at), meetings(status)
```

**Design notes:**
- `segments` is stored as a JSON-serialised TEXT column — avoids a segments table with thousands of rows per meeting
- `recurring` is INTEGER (SQLite has no boolean): 1 = recurring, 0 = not
- Foreign keys enforced via `PRAGMA foreign_keys = ON` on every connection
- All JSON arrays stored as TEXT; frontend parses them with `JSON.parse()`

### Migration Pattern

```python
_MIGRATIONS = [
    "ALTER TABLE action_items ADD COLUMN priority_score INTEGER DEFAULT 0",
    "ALTER TABLE action_items ADD COLUMN priority_level TEXT DEFAULT 'low'",
    "ALTER TABLE action_items ADD COLUMN recurring INTEGER DEFAULT 0",
]

def get_connection() -> sqlite3.Connection:
    for sql in _MIGRATIONS:
        try:
            conn.execute(sql)
            conn.commit()
        except Exception:
            pass  # column already exists
```

Every call to `get_connection()` runs all migrations idempotently. New columns can be added to `_MIGRATIONS` and will be applied on next connection.

### Connection Management

Every function creates its own connection and closes it in a `finally` block. No connection pool. `conn.row_factory = sqlite3.Row` enables dict-style access; `dict(row)` converts to plain dict before returning.

### Key Query — `find_meetings_by_entities()`

Single batch query with `WHERE e.text IN (?, ?, ...)` over all entity texts. The `idx_entities_text` index makes this efficient as the database grows. `DISTINCT` prevents duplicate rows for meetings sharing multiple entities.

---

## 15. API Layer — api/main.py

### Application Lifecycle

`lifespan` context manager calls `create_schema()` once on server start — creates all tables and indexes if not present (idempotent `CREATE TABLE IF NOT EXISTS`).

### CORS Configuration

Allowed origins: `localhost:5173`, `localhost:3000`, `127.0.0.1:5173`. Designed for local deployment only.

### Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Returns `{"status": "ok", "db": "connected"}` |
| POST | `/meetings/process` | Upload audio → full pipeline → complete session response |
| GET | `/meetings` | Paginated list (`limit`, `offset` query params) |
| GET | `/meetings/{session_id}` | Full detail: meeting + transcript + actions + summary |
| GET | `/meetings/{session_id}/transcript` | Transcript only |
| GET | `/meetings/{session_id}/actions` | Action items, ordered by `priority_score DESC` |
| GET | `/meetings/{session_id}/export` | FileResponse for `.md` or `.json` |

**Error handling in `process_meeting()`:** `ValueError` (unsupported format) → HTTP 422. All other exceptions → HTTP 500.

**Export note:** Path is reconstructed from `OUTPUT_DIR` + `session_id`. If the server restarts with a different `OUTPUT_DIR`, export returns 404.

---

## 16. Live Recording System

### mic_agent.py — State Machine

```python
SAMPLE_RATE = 16000
_recordings: dict[str, dict] = {}  # process-level state, keyed by session_id
```

Each session entry:
```python
state = {
    "recording": True,
    "chunks": [],           # 0.5s float32 audio blocks at 16kHz
    "partial_transcript": "",
    "duration_s": 0.0,
    "started_at": time.time(),
    "error": None,
}
```

**Recording thread:** `sounddevice.InputStream` captures 0.5-second blocks of 32-bit float samples at 16 kHz mono. Main loop copies `chunks` to state every 100ms for safe reads.

**Stop and export:** Sets `recording=False`, sleeps 0.6s to flush last block, concatenates all chunks into NumPy array, converts float32 → int16, writes WAV bytes to in-memory `BytesIO`. WAV bytes fed directly to `run_pipeline()`.

### api/live.py — Router

```python
PARTIAL_INTERVAL_S = 12   # partial transcription every 12 seconds
MIN_AUDIO_S = 4           # don't attempt partial transcription under 4 seconds
```

**`POST /live/start`:** Calls `mic_agent.start_recording()`, spawns partial-transcription daemon thread, returns `session_id` immediately.

**Partial transcription loop:** Reuses Whisper model singleton. Sleeps 12s, re-transcribes full accumulated audio buffer with `beam_size=3` (faster). Updates `partial_transcript` in state. Exits when `recording=False`.

**`POST /live/stop/{session_id}`:** Calls `mic_agent.stop_recording()` → WAV bytes → `run_pipeline()`. `mic_agent.cleanup()` called in `finally` block regardless of pipeline outcome. Response shape identical to `process_meeting()`.

---

## 17. Frontend — React/Vite

### Build Configuration — vite.config.ts

```typescript
proxy: {
    "/meetings": "http://localhost:8001",
    "/live":     "http://localhost:8001",
    "/health":   "http://localhost:8001",
}
```

All API paths proxied to backend on port 8001. `api.ts` uses `BASE = ""` (relative paths) — no hardcoded backend URL in frontend code.

### State Machine in App.tsx

Two primary state variables drive four rendered views:

```typescript
const [processing, setProcessing] = useState(false);
const [result, setResult] = useState<MeetingResult | null>(null);
const showEmpty = !processing && !result;
```

| Condition | View |
|---|---|
| `view === "live" && !result` | `<LiveRecording>` |
| `processing` | `<PipelineProgress>` |
| `result !== null` | `<MeetingResults>` |
| `showEmpty` | `<DropZone>` |

AnimatePresence wraps the content area. `<MeetingResults>` uses spring transition: `stiffness: 260, damping: 28`.

### getMeeting() — History Shape Normalisation

`GET /meetings/{session_id}` returns a different shape than the live pipeline. `getMeeting()` in `api.ts` normalises it to the same `MeetingResult` interface:
- `segments`: parsed from JSON TEXT
- `topics`: parsed from `summary.key_topics` JSON TEXT
- `action_items`: flat DB columns reconstructed into nested `priority: {score, level}` object

### PipelineProgress.tsx — Visual Simulation

The progress UI is entirely simulated. Hard-coded dwell times per agent (in ms):
```
Transcription: 8000ms, Perception: 3500ms, Reasoning: 2500ms, Decision: 1000ms, ...
```

Each agent row transitions `"waiting" → "running" → "done"`. The actual HTTP response terminates the animation immediately when it arrives.

### EvaluationPanel.tsx — Animated SVG Gauges

```typescript
<motion.circle
    strokeDasharray={`${2 * Math.PI * 28}`}
    initial={{ strokeDashoffset: 2 * Math.PI * 28 }}
    animate={{ strokeDashoffset: 2 * Math.PI * 28 * (1 - value) }}
    transition={{ duration: 0.8, ease: "easeOut" }}
/>
```

Filling arc animation representing score percentage. Colour thresholds: `≥75%` → green, `≥50%` → amber, below → red.

### TranscriptView.tsx — Display Priority

1. If `speakerTurns.length > 0`: speaker-attributed rows with coloured labels
2. Else if `segments.length > 0`: timestamped segments, no speaker labels
3. Else: raw `transcript` string as monospace pre-wrapped text

---

## 18. How It All Connects — End-to-End Data Flow

### Step 1 — File Upload
User drops file onto `DropZone.tsx`. `App.tsx` sets `processing=true`. `api.processAudio(file)` calls `POST /meetings/process`. HTTP connection stays open.

### Step 2 — Session Creation
`run_pipeline()` calls `new_session(str(uuid.uuid4()))` — zero-value dict with fresh UUID.

### Step 3 — Input Agent
Validates extension, writes bytes to `data/audio/{session_id}/original.{ext}`, probes duration.

### Step 4 — Transcription Agent
Loads Whisper singleton. Transcribes with `beam_size=5, vad_filter=True, language=None`. Materialises segments. Sets `raw_transcript`, `segments`, `language`, fills `duration_s` if 0.

### Step 5 — Perception Agent
Checks language. If English: loads spaCy singleton, runs NER + topic extraction + sentiment on full transcript. Runs speaker gap heuristic on segments. Sets `entities`, `topics`, `sentiment`, `speaker_turns`.

### Step 6 — Memory Agent
Generates title from entities/topics. `insert_full_session()` — atomic transaction: meetings + transcripts + speakers + entities. Sets `meeting_id`.

### Step 7 — Context Agent
Batch-queries DB for past meetings sharing entity texts. Fetches summaries. Sets `context_window`.

### Step 8 — Reasoning Agent
Iterates segments → sentences → per-sentence checks. Sets `insights` with action items, risks, decisions, open questions, dominant topics, context reference count.

### Step 9 — Decision Agent
Classifies meeting type and urgency from insight counts. Builds `decision_manifest` boolean gates.

### Step 10 — Output Agent
Builds markdown summary respecting manifest gates. `insert_full_output()` — atomic: summaries + action_items + `meetings.status='complete'`. Writes `summary.md` and `output.json`.

### Step 11 — Evaluation Agent
Loads ground truth. Finds best-matching case by Jaccard. Computes precision/recall/F1. Sets `evaluation`.

### Step 12 — API Response
Handler returns flat JSON with all session fields. TCP connection closes.

### Step 13 — Frontend State Update
`setResult(data)` fires. AnimatePresence transitions to `<MeetingResults>`. Sidebar refreshes via `GET /meetings`.

### Step 14 — Rendered Result
Default tab: Summary. Meta chips show duration, language, meeting type, urgency, sentiment. Topic badges. Markdown summary. Action items table sorted by priority. Risks, open questions, decisions in tabs. Intelligence tab: entities grid + sentiment. Evaluation tab: gauge visualisation.

---

## 19. Design Decisions and Trade-offs

### No LLM in the Pipeline

The system deliberately avoids any LLM call. Every extraction step uses either a statistical model (Whisper for ASR, spaCy for NER) or deterministic rule sets (keyword lists, modal verb patterns). Reasons:

1. **Reproducibility.** Given the same audio, the system produces the same output every time.
2. **No API dependency.** Runs fully offline — no API key, no latency from remote inference, no cost per request, no privacy concern.
3. **Transparency.** Every extracted item can be traced to a specific rule — valuable for academic evaluation.

The cost: keyword-based extractors produce false positives in casual speech, miss idiomatically expressed action items without modal verbs, and fail entirely for non-English audio.

### Session Dict as Shared State

A plain Python dict rather than a typed dataclass or Pydantic model. Any agent can add keys without modifying a shared schema file. The pattern where each `agent.run()` both mutates in place and returns it is slightly redundant but makes the data flow visually explicit in `pipeline.py`.

### SQLite as the Database

Zero infrastructure: no server process, no connection string, no installation beyond stdlib. Appropriate for single-user local use. The constraint: SQLite's write lock prevents concurrent pipeline runs from writing simultaneously.

### Synchronous HTTP Request for Long-Running Pipeline

The pipeline runs inside the FastAPI request handler. For long audio on CPU, the HTTP request hangs for 30–120+ seconds. Not implemented as async because single-user local use case does not typically involve concurrent requests, and a task queue adds complexity beyond university project scope.

### Partial Transcription via Daemon Threads

Two daemon threads per live session (mic capture, periodic transcription). Daemon threads die when the main process dies. `cleanup(session_id)` causes the transcription loop condition to return `False` on next check, terminating cleanly.

### Frontend Animation as Simulation

`PipelineProgress.tsx` animates with pre-assigned dwell times. Acceptable because the backend has no mechanism to stream progress. Creates sense of activity and communicates what the system is doing, even though timing is approximate.

---

## 20. Known Limitations and Failure Modes

### Non-English Audio

All intelligence extraction fails silently for non-English audio. Whisper transcribes correctly, but Agent 3 returns empty entities, topics, and sentiment. Agent 6 produces zero action items (empty `people` set), zero risks (English keywords), zero decisions, zero questions. The `sentiment["note"]` field communicates the limitation. Arabic/Egyptian Arabic is the most practically significant case.

### Speaker Diarisation Quality

Speaker turn heuristic cannot distinguish two speakers. Any gap ≥ 1.5 seconds increments the counter — a single speaker who pauses becomes multiple speakers. Speaker IDs have no relationship to real identities.

### Action Item False Negatives

Requires PERSON entity from spaCy. Role-based references ("the PM", "the client", "the dev team") with no proper names produce zero action items regardless of how many tasks are discussed.

### Risk False Positives

Despite quality filters, common meeting phrases like "we have an issue with the timeline" match as risks. The 8-word minimum helps but does not eliminate false positives in conversational speech.

### Synchronous Blocking HTTP

Reverse proxies with aggressive timeout settings (60s default) will drop the connection before a long pipeline completes, producing a 502/504 at the proxy while the pipeline continues and saves to the DB. Client never receives the result.

### No Authentication

Anyone who can reach port 8001 can access all meetings. Designed for single-user local deployment only.

### Ground Truth Requires Manual Authoring

No tooling exists to create `ground_truth.json`. Every case must be manually written with expected entities, action items, risks, decisions, and sentiment. The evaluation agent effectively never runs against real meetings.

### Export File Path Dependency

Export endpoint reconstructs path from `OUTPUT_DIR` + `session_id`. If the server restarts with a different `OUTPUT_DIR`, or output files are moved, the endpoint returns 404. File paths are not stored in the database.

---

## 21. Environment Configuration

| Variable | Default | Used In | Description |
|---|---|---|---|
| `AUDIO_DIR` | `data/audio` | `input_agent.py` | Directory for saved audio files |
| `OUTPUT_DIR` | `data/outputs` | `output_agent.py`, `main.py` | Directory for generated markdown/JSON |
| `DB_PATH` | `data/meeting_intelligence.db` | `database.py` | SQLite database file path |
| `WHISPER_MODEL_SIZE` | `base` | `transcription_agent.py` | Model size: `tiny`, `base`, `small`, `medium`, `large-v3` |
| `WHISPER_DEVICE` | `cpu` | `transcription_agent.py` | Inference device: `cpu` or `cuda` |
| `SPACY_MODEL` | `en_core_web_sm` | `perception_agent.py` | spaCy model name |
| `GROUND_TRUTH_PATH` | `data/ground_truth.json` | `evaluation_agent.py` | Path to evaluation ground truth file |

Loaded via `python-dotenv`'s `load_dotenv()` in `api/main.py`. Agents read directly from `os.getenv()`. Vite dev server proxy target configured in `vite.config.ts` pointing to `http://localhost:8001`.

---

*End of technical documentation.*
