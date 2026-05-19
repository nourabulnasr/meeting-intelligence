# Meeting Intelligence System — Full State Analysis Report
**Date:** 2026-05-16 | **Analyst:** Claude Code (analysis-only pass, no code changed)

---

## Skills / Agents Loaded for This Session

Skills loaded: WEBDEV_BRAIN (backend/API task), audit, critique  
Agents loaded: python-expert (code tracing), quality-engineer (test coverage), root-cause-analyst (failure tracing), system-architect (architecture), self-review  
Aesthetic standard applied: n/a — this is a code audit, not a creative or UI task.  
Proceeding.

---

## What Was Actually Run

- Read every agent file, core file, API, frontend, tests, .env, PROJECT.md, README.md
- Ran `pytest tests/test_agents.py -v` → real output below
- Ran `pytest tests/test_pipeline.py -v` → real output below
- Ran Python tracing scripts for: Context Agent DB behavior, Reasoning Agent on real transcript, Decision Agent logic depth, speaker detection algorithm, sentiment algorithm, topic quality, FastAPI async vs sync, deprecation warnings, DB schema and indexes, entity counts
- Inspected stored `output.json` and `summary.md` from completed pipeline runs

---

## SECTION 1 — Does It Run at All?

**Short answer: Yes, it runs. All tests pass. The pipeline is functional end-to-end.**

### Test results — verbatim

```
pytest tests/test_agents.py -v
============================= test session starts =============================
platform win32 -- Python 3.11.0, pytest-9.0.3
14 passed in 5.61s

pytest tests/test_pipeline.py -v
============================= test session starts =============================
4 passed in 22.17s
```

### Startup check

`from api.main import app` imports cleanly. DB creates schema on startup. 10 meetings are already stored from prior runs.

### Errors and warnings found during startup

**1. FastAPI deprecation warning — `@app.on_event("startup")`**  
File: `api/main.py:22`  
The `on_event` decorator is deprecated in FastAPI 0.115. Running the import with `DeprecationWarning` as an error raises:  
```
DeprecationWarning: on_event is deprecated, use lifespan event handlers instead.
```
This prints a warning in the terminal on every startup. Not a crash but visible and unprofessional.

**2. `run.sh` does not work on Windows without WSL or Git Bash**  
File: `run.sh`  
The README says "Run: `bash run.sh`". On Windows 11 with PowerShell, this requires either WSL or Git Bash. No Windows-native startup script exists.

**3. No git repository**  
The project directory has no `.git` folder. `git status` returns `fatal: not a git repository`. No version history exists on disk.

**4. ffmpeg not installed**  
`pydub` is available but `ffmpeg` is not on PATH. This means:  
- `.mp3` / `.m4a` / `.ogg` / `.flac` uploads → `_get_duration()` returns `0.0`  
- Whisper corrects this during transcription (line 52-53 of `transcription_agent.py`)  
- So it does not crash, but advertised format support for non-WAV is incomplete

**5. `librosa` listed in PROJECT.md tech stack, not in `requirements.txt`, not installed**  
This is a documentation inconsistency, not a runtime error. `input_agent.py` uses `pydub`, not `librosa`.

### Sample audio pipeline run

Used `tests/sample_audio/speech_test.wav`. Pipeline completes, writes `summary.md` and `output.json` to `data/outputs/{session_id}/`. Stored outputs from prior runs confirm this worked. See the stored `output.json` in `data/outputs/a7072caf.../` for a concrete example.

---

## SECTION 2 — Architecture Trace

### Per-agent table

| Agent | Reads from session | Writes to session | Real behavior | Matches README? |
|---|---|---|---|---|
| **Input** | `session_id` (constructor arg), `file_bytes`, `filename` | `audio_path`, `file_format`, `duration_s` | Validates extension against allowlist, saves file to disk, reads WAV header for duration or falls back to pydub (needs ffmpeg) | **Yes** |
| **Transcription** | `audio_path` | `raw_transcript`, `segments`, `language` | Lazy Whisper generator consumed into list. `compute_type="int8"`, `beam_size=5`, `vad_filter=True`. Auto-detects language. Singleton model — only loaded once per process | **Yes** |
| **Perception** | `raw_transcript`, `segments` | `entities`, `topics`, `sentiment`, `speaker_turns` | spaCy NER with frequency counting and context sentence capture. Topics = noun chunks (noisy, see Section 3). Sentiment = bag-of-words keyword match, no negation handling. Speaker detection = segment gap ≥ 1.5s threshold | **Partial** — speaker claim is overstated |
| **Memory** | full session post-Perception | `meeting_id` | Opens 4 separate SQLite connections for 4 inserts (meetings, transcripts, speakers, entities). Sets status to `processing` initially. Generates meeting title from `topics[0]` | **Yes** |
| **Context** | `entities`, `meeting_id` | `context_window` | Loops through each entity, runs one DB query per entity (`find_meetings_by_entity`). Excludes current meeting. Attaches up to 300 chars of related meeting summary. Correctly returns empty list on first meeting | **Yes** |
| **Reasoning** | `segments`, `entities`, `context_window` | `insights` | Regex sentence split. Action items: require both a modal verb AND a PERSON entity in same sentence. Risks: keyword match. Decisions: keyword match. Deduplication with `seen` sets. Uses `context_window` only to count references, not its content | **Yes** — but see gap list |
| **Decision** | `insights`, `duration_s` | `decision_manifest` | Maps boolean presence of each insight type to a generation flag. Always generates summary. Includes full transcript only if duration > 5 min. No scoring, thresholding, or prioritization | **Partial** — "decision logic" claim is thin |
| **Output** | `insights`, `decision_manifest`, `meeting_id`, `session_id` | `outputs` + files | Writes `summary.md` and `output.json`. Inserts action items to DB. Inserts summary row. Updates status to `complete`. Manifest gates which sections appear in markdown | **Yes** |

### Notes on what Reasoning Agent actually does with `context_window`

The README says: "Reasoning Agent — Synthesize insights using context from past meetings." In reality, `reasoning_agent.py:70` does this:

```python
"context_references": len(context_window),
```

That is the entire use of `context_window` in the Reasoning Agent. It counts the related meetings and stores the count. It does not change the reasoning logic based on past meeting content. The content of `context_window` is only used in the Output Agent to render a note: `"N related past meeting(s) found in memory."`

An examiner will ask exactly this question. See Section 6, question 4.

---

## SECTION 3 — The Honest Gap List

### BROKEN

**B1. `@app.on_event("startup")` deprecated — `api/main.py:22`**  
Raises a `DeprecationWarning` on every server start. FastAPI 0.115 has `lifespan` as the replacement. This is not a crash but it is visible output at the viva.

**B2. `api/models.py` is dead code — `api/models.py:1-15`**  
`ProcessResponse` and `HealthResponse` are defined but never imported or used anywhere in `api/main.py` or anywhere else in the codebase. The actual response from the `/meetings/process` endpoint returns a raw dict, not a validated Pydantic model. The `response_model=` parameter is never set on any route. This is dead code.

**B3. `frontend/components/` does not exist**  
`PROJECT.md` lines 259-263 document `frontend/components/upload.py`, `results.py`, `history.py` as part of the project structure. None of these files exist. The entire frontend is a single monolithic `app.py`. If an examiner checks the directory tree during the viva, this discrepancy is visible.

**B4. No git history**  
The project is not a git repository. If the examiner asks to `git log` to see development history, there is nothing.

**B5. Speaker detection does not work on real meetings**  
Confirmed by running on stored meeting data: all 3 segments get assigned to `Speaker 1` even though a 2s gap exists between segments. The Whisper VAD filter produces gaps of ~0.88s between speech segments — below the 1.5s threshold. In a real multi-person meeting, natural back-and-forth has even shorter gaps. The algorithm will assign nearly everything to a single speaker.

Stored output confirms this:
```json
"speaker_turns": [
  {"speaker_id": "Speaker 1", "start": 0.0, "end": 4.24},
  {"speaker_id": "Speaker 1", "start": 5.12, "end": 9.92},
  {"speaker_id": "Speaker 1", "start": 10.8, "end": 18.24}
]
```
Three "turns," all Speaker 1.

### INCOMPLETE

**I1. Topics list contains noise**  
The topic extraction returns noun chunks without filtering proper nouns or named entities. From the actual stored meeting output:  
```json
"topics": ["the project deadline", "ahmed", "the slides", "friday", "the budget", "a risk", "the vendor", "delivery"]
```
"ahmed", "friday", "a risk" are not meeting topics. They are a PERSON entity, a DATE entity, and a risk signal noun chunk. spaCy entities are already available at this point in the pipeline and could be used to filter the topic list, but are not.

**I2. Meeting titles are not unique or informative**  
Title logic in `memory_agent.py:7`: `topics[0].title() if topics else f"Meeting {session['session_id'][:8]}"`. The stored database shows:  
```
id=24 status=complete title=The Project Deadline
id=23 status=complete title=The Project Deadline
id=22 status=complete title=The Project Deadline
id=21 status=complete title=The Project Deadline
id=20 status=complete title=The Project Deadline
```
Five consecutive meetings, identical titles. Every meeting using the speech_test.wav gets the same title.

**I3. Decision Agent has no actual decision logic**  
The entire decision logic is:
```python
"generate_summary": True,
"generate_actions": len(insights.get("action_items", [])) > 0,
"generate_risks": len(insights.get("risks", [])) > 0,
"generate_decisions": len(insights.get("key_decisions", [])) > 0,
"generate_questions": len(insights.get("open_questions", [])) > 0,
"include_full_transcript": duration_s > 300,
```
This is boolean presence detection, not decision-making. "If there are items, generate the section for items" is not a decision. The agent paradigm claims an agent decides based on goals and context. This agent has no goals encoded and no conditionals that could cause non-obvious behavior.

**I4. Reasoning Agent uses context_window as a count only**  
As described in Section 2. The content of past meetings is fetched, stored in `context_window`, passed to the Reasoning Agent, and then counted. The past meeting summaries are never read or used to change the reasoning output.

**I5. Memory Agent uses 4 separate DB connections for 4 inserts**  
`memory_agent.py` calls `database.insert_meeting()`, `database.insert_transcript()`, `_insert_speakers()`, `database.insert_entities()` — each opens a connection, writes, commits, closes. These 4 operations are not in a single transaction. If any insert fails after `insert_meeting()`, the meeting row exists with no transcript, speaker, or entity data.

**I6. `run.sh` is bash only**  
Windows users need WSL, Git Bash, or a PowerShell equivalent. None is provided.

### WEAK

**W1. Sentiment algorithm cannot handle negation**  
`perception_agent.py:87-95`: The algorithm splits the text into tokens and intersects with positive/negative word sets. "Not risky" scores as negative (because "risky" is not in the set, but more importantly it does NOT prevent false matches). Sentences like "The project is not delayed" will score as negative if "delay" appears, regardless of "not". No bigram or negation handling.

**W2. Reasoning Agent action items miss sentences without PERSON entities**  
This is actually correct behavior, but it produces false negatives. "The team should review the contract" has a modal verb and is an action item — but there is no PERSON entity, so it is skipped. In meetings where participants are referred to as "the team," "we," or "everyone," zero action items will be extracted even if there are clear commitments.

**W3. Context Agent makes N separate DB round-trips**  
For a meeting with 50 entities, the context agent makes 50 separate `find_meetings_by_entity()` calls. Each is a new connection open, query, connection close. With an index on `entities(text)`, each query is fast individually, but the pattern is suboptimal. A single query using `WHERE e.text IN (...)` would replace all 50.

**W4. `process_meeting` is async but calls synchronous pipeline code**  
`api/main.py:33`: `async def process_meeting`. Inside, it calls `run_pipeline()` which is a plain synchronous function containing Whisper transcription (potentially minutes of CPU work). Calling sync code inside an async FastAPI handler without `run_in_executor` blocks the uvicorn event loop. While the current single-user use case does not expose this, it is architecturally incorrect.

**W5. The `partial_transcribe_loop` in `api/live.py` loops with `time.sleep()`**  
`api/live.py:82-102`: A background thread runs a loop with `time.sleep(12)` between Whisper calls. The thread is a daemon thread. If the server shuts down mid-recording, the thread is killed without cleanup. The `_recordings` dict in `mic_agent.py` is accessed from both the daemon thread and the main FastAPI thread without a lock.

---

## SECTION 4 — Test Reality

### What exists

| Test file | Tests | What they cover |
|---|---|---|
| `tests/test_agents.py` | 14 | Input Agent (3), Perception Agent (5), Reasoning Agent (4), Decision Agent (2) |
| `tests/test_pipeline.py` | 4 | Full pipeline with real audio (4) |

**All 18 tests pass.** Confirmed by running both test files.

### What is NOT tested

- **Memory Agent** — no unit test. The `test_pipeline.py` tests confirm the DB is written (`test_pipeline_persists_to_db`) but there are no unit tests verifying individual DB inserts fail gracefully or that the 4-connection pattern is consistent.
- **Context Agent** — no unit test. Covered implicitly by `test_pipeline_context_grows_with_repeated_runs` only.
- **Output Agent** — no unit test for the markdown formatting logic. File existence is covered in `test_pipeline_output_files_exist`.
- **API endpoints** — zero tests. No `TestClient` tests for `/meetings/process`, `/meetings`, `/meetings/{id}`, `/meetings/{id}/transcript`, `/meetings/{id}/actions`, `/meetings/{id}/export`, `/health`.
- **Live mode** — zero tests. `mic_agent.py` and `api/live.py` have no tests.
- **Error paths** — the pipeline's `try/except` in `api/main.py:41-46` is untested. What happens if Whisper model download fails? If spaCy model is not installed? These paths are not covered.
- **Edge cases** — empty audio (silent 2s wav passes input agent and gets through — test `test_input_agent_empty_file` passes the empty WAV silently but an empty WAV with valid headers won't crash anything).

### Critical untested path

A corrupt or zero-length WAV that passes the extension check will reach Whisper and may produce an unhelpful stack trace rather than a user-friendly error. No test covers this.

---

## SECTION 5 — Scaling Assessment

### 60-minute meeting (assessment only, no optimization done)

**Transcription time:**  
Whisper `base` model on CPU transcribes at roughly 1x real-time (varies by hardware). A 60-minute recording will take 30-90 minutes. The pipeline is synchronous. The FastAPI `process_meeting` endpoint blocks the event loop for this entire duration. Streamlit's `timeout=600` (10 minutes) will hit before transcription completes. The user will see a timeout error even though transcription is still running in the backend.

**Segment list size:**  
A 60-minute meeting produces approximately 400-700 Whisper segments. These are stored as a JSON string in the `transcripts` table. At ~60 chars per segment dict, this is ~40KB stored in a single SQLite TEXT cell. Manageable, but the entire JSON string is loaded into memory on every GET call to `/meetings/{id}/transcript`.

**spaCy NLP:**  
spaCy processes the full `raw_transcript` as a single `doc`. For a 60-minute transcript (~9,000 words / ~60,000 chars), this is fast (a few seconds). Not a bottleneck.

**Speaker detection:**  
400-700 segments all processed in a single Python loop. The 1.5s gap threshold will almost certainly assign everything to Speaker 1 for a real conversation, as discussed in Section 3.

**Summary output:**  
If `include_full_transcript` is True (duration > 5 min = 300s, which 60 minutes triggers), the full transcript text is embedded in the markdown summary file. For 60 minutes this is ~9,000 words inline in a `.md` file — large but not breaking.

### 100 stored meetings (assessment only)

**Context Agent query scaling:**  
A meeting with 50 entities makes 50 separate DB calls. With 100 meetings × 10 entities each = 1,000 entity rows indexed by `idx_entities_text`. Each query is fast due to the index. But 50 network round-trips (even to localhost SQLite) add up. For a meeting with 200 entities (long real meeting), this is 200 round-trips.

**Context window explosion:**  
If a common entity (e.g., a company name "Acme") appears in 50 past meetings, all 50 will appear in `context_window`. The context window is stored in the session dict and returned to the frontend. At 300 chars per entry × 50 = 15,000 chars of context. No cap or pagination on the context window size.

**Title collisions:**  
100 meetings all named "The Project Deadline" if they share a first noun chunk. The sidebar in Streamlit would show 100 items all with the same title and date as only differentiator.

**No index on `meetings.status`:**  
`find_meetings_by_entity()` in `database.py:197-211` filters by `m.status = 'complete'`. There is no index on the `status` column. With 100 meetings, the JOIN between `entities` and `meetings` must scan all `meetings` rows to filter by status. The `idx_entities_text` index handles the entity side, but the status filter is a full scan.

---

## SECTION 6 — Viva Risk List

The 10 questions most likely to be asked, with honest assessments of how the current code handles them.

---

**Q1: "Walk me through what the Decision Agent actually decides, and why."**  
*Why the current code fails it:* The decision logic is:  
```python
"generate_actions": len(insights.get("action_items", [])) > 0
```
Every flag is just "does this list have items." An examiner will immediately say: "That's just a boolean check, not a decision. What if there are 50 action items and 0 decisions — does the agent decide anything differently?" No, it doesn't.  
*Minimal fix:* Add one non-trivial decision rule. Example: "If risk count ≥ 3, set `urgency_flag: high` and always include full transcript regardless of duration." Now the agent has actual conditional behavior with a rationale.  
*Effort:* S

---

**Q2: "How does your speaker turn detection work, and can you show me it detecting two speakers?"**  
*Why the current code fails it:* Demoed on the stored output, all three segments are Speaker 1. The threshold is 1.5s but Whisper's VAD-filtered segments have 0.88s gaps. The algorithm will almost never produce Speaker 2 in a real meeting unless there is a long pause.  
*Minimal fix:* Either lower the threshold to 0.5s (risky — might over-segment), or document this as a known limitation in the README with a clear explanation: "Speaker diarization without pyannote-audio is not reliable. This heuristic detects long pauses, not voice changes." An examiner respects honesty more than a broken claim.  
*Effort:* S

---

**Q3: "Your topics list contains 'ahmed' and 'a risk'. Are those meeting topics?"**  
*Why the current code fails it:* Topic extraction returns raw noun chunks without filtering. Named entities (PERSON, DATE, ORG) and risk signal phrases appear as topics because the perception agent doesn't cross-reference the entity list it already extracted.  
*Minimal fix:* Filter noun chunks by removing those whose root text matches any extracted entity with label PERSON, DATE, or ORG. One additional loop in `_extract_topics()`.  
*Effort:* S

---

**Q4: "How does the Reasoning Agent use context from past meetings?"**  
*Why the current code fails it:* It doesn't. `reasoning_agent.py:70`:  
```python
"context_references": len(context_window),
```
The context is counted and then ignored. The past meeting summaries are never read to influence the current reasoning output.  
*Minimal fix:* Add one line: if `context_window` is non-empty, append a "Context from past meetings" section to the `insights` dict listing the related meeting titles. This makes the context visible in the output and demonstrates the Context → Reasoning data flow.  
*Effort:* S

---

**Q5: "Why do all five of these meetings have the same title?"**  
*Why the current code fails it:* Title generation is `topics[0].title()`. The first noun chunk of the sample audio is always "the project deadline," so all runs produce "The Project Deadline."  
*Minimal fix:* Use the most frequent PERSON or ORG entity if available, combined with the first topic noun chunk. Or use the first sentence of the transcript as a title seed and truncate to 60 chars.  
*Effort:* S

---

**Q6: "What happens if I upload a 30-minute recording? Does the UI wait?"**  
*Why the current code fails it:* The pipeline is synchronous. The FastAPI `async` handler calls `run_pipeline()` which blocks the event loop. Streamlit has `timeout=600` but Whisper base on CPU for 30 minutes of audio could take 15-45 minutes. The request will timeout. The transcription will continue in the background but Streamlit won't receive the response.  
*Minimal fix:* Add explicit documentation in the README: "CPU transcription is real-time or slower. For recordings over 10 minutes, expect proportionally longer wait times." For the viva, you can also explain that switching to `tiny` model speeds this up significantly.  
*Effort:* S (documentation), L (real async fix)

---

**Q7: "What is the agent interface contract in your system? How do agents communicate?"**  
*Why this question comes up:* The project description says "Eight agents share a single MeetingSession dictionary." This is the strongest architectural claim.  
*Why the current code handles it well:* Every agent has `def run(session: dict) -> dict`. The pipeline chains them: `session = agent.run(session)`. This is clean, defensible, and visible. The session object is well-defined in `core/session.py`.  
*Risk:* Examiner may push: "Is this really multi-agent, or just a pipeline of functions?" You need to explain the agent-theoretic framing: each agent has its own percept (what it reads), action (what it writes), and tool (what library it uses). The shared session is the environment.  
*Effort:* Preparation only (no code change needed)

---

**Q8: "How does your memory agent use a database? Show me the schema."**  
*Why the current code handles it partially well:* The schema is solid (6 tables, correct foreign keys, two indexes). The examiner will likely be satisfied. But the 4 separate connection-open-close cycles with no transaction wrapping is visible if they read the code.  
*Minimal fix:* Wrap the 4 inserts in a single connection and transaction in `memory_agent.py`. This also prevents partial writes if any insert fails.  
*Effort:* S

---

**Q9: "How does your system handle non-English meetings?"**  
*Why this is a live risk:* The stored database actually contains Arabic and Portuguese topics from past runs. Whisper auto-detects language. But spaCy `en_core_web_sm` is English-only. NER on Arabic text will return zero entities. Topics from noun chunks will return nothing meaningful. Sentiment on Arabic will return "neutral" (no word matches in the English keyword lists).  
*Minimal fix:* Document the limitation. Add a note in the output if `session["language"] != "en"`: "NER, sentiment, and topic extraction are English-only. Transcript is available but entities and insights may be incomplete."  
*Effort:* S

---

**Q10: "Are there any risks in your architecture you'd address with more time?"**  
This is an invitation. The honest answer is:  
1. Speaker diarization requires a dedicated model (pyannote-audio) — gap-based detection is a heuristic  
2. The Decision Agent needs richer logic  
3. Topics need entity filtering  
4. Long audio blocks the event loop (synchronous pipeline in async handler)  
5. The system is single-user only (no concurrent processing)  
Being able to name these confidently demonstrates architectural awareness, not weakness.

---

## SECTION 7 — Recommended Work, Prioritized

### Must fix to not lose marks (no these = direct examiner failure)

| # | Fix | File | Effort |
|---|---|---|---|
| 1 | Add one non-trivial rule to Decision Agent (e.g., urgency classification based on risk count) | `agents/decision_agent.py` | S |
| 2 | Filter entity labels from topics list (remove PERSON, DATE, ORG from topics output) | `agents/perception_agent.py` | S |
| 3 | Document speaker detection limitation in README — don't claim it works as speaker diarization | `README.md` | S |
| 4 | Add a note in Reasoning Agent output or README that context_window content is not currently used to change reasoning — or add the one-liner that makes it visible | `agents/reasoning_agent.py` or `README.md` | S |

### Would gain bonus marks

| # | Fix | File | Effort |
|---|---|---|---|
| 5 | Fix meeting title generation — use most frequent named entity, not first noun chunk | `agents/memory_agent.py` | S |
| 6 | Fix `@app.on_event` deprecation — use `lifespan` context manager | `api/main.py` | S |
| 7 | Wrap Memory Agent's 4 DB inserts in a single transaction | `agents/memory_agent.py`, `core/database.py` | S |
| 8 | Add a language guard in Perception Agent — if language != 'en', skip NER and sentiment | `agents/perception_agent.py` | S |
| 9 | Delete or implement `api/models.py` — currently dead code | `api/models.py` | S |
| 10 | Initialize git repository and make a first commit | Project root | S |

### Polish (only if time allows)

| # | Fix | File | Effort |
|---|---|---|---|
| 11 | Batch Context Agent entity queries into a single `WHERE text IN (...)` call | `agents/context_agent.py`, `core/database.py` | M |
| 12 | Add index on `meetings.status` for the context query filter | `core/database.py` | S |
| 13 | Add `TestClient` tests for at least 2 API endpoints | `tests/test_api.py` (new) | M |
| 14 | Make pipeline non-blocking with `asyncio.run_in_executor` | `api/main.py`, `core/pipeline.py` | L |
| 15 | Add PowerShell startup script (`run.ps1`) for Windows | Project root | S |

---

## Summary State Assessment

The system is functional. All 18 tests pass. The pipeline runs end-to-end. The architecture is clean and defensible — the shared session dict, 8-agent chain, and SQLite memory are all correctly implemented.

**The viva risk is not in the infrastructure — it is in the intellectual claims.** The three weakest points are:

1. The Decision Agent makes no real decisions (Q1 above — the most likely examiner target)
2. Speaker detection is broken in practice but not documented as a limitation (Q2)
3. Topics are noisy and include non-topics (Q3)

Fixing Q1 and Q2 takes under 30 minutes of effort and prevents the two highest-probability viva failures. Everything else in this report is secondary to those two.

---

*Report ends. No code was changed during this analysis. All findings are from read-only inspection and test execution.*
