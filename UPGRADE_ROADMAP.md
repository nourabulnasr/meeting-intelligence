# Meeting Intelligence System — Upgrade and Enhancement Roadmap

**Project:** University Graduation Project — 9-Agent Offline Meeting Processor
**Analysis Date:** 2026-05-19
**Scope:** All limitations identified through direct code inspection across all nine agents, the FastAPI layer, the React UI, and the SQLite persistence layer.

---

## Tier 1 — Quick Wins (1–3 days each)

### T1.1 — Fix the Action Item Assignee Gate

**What:** Remove the hard requirement for a spaCy PERSON entity before an action item can be recorded.

**Why:** In `reasoning_agent.py:53`, the condition `_has_any(s_lower, _ACTION_MODALS) and not _is_question(sentence) and assignee` silently discards clearly stated tasks when no named person is detected. "We need to submit the proposal by Friday" produces zero action items because spaCy detected no PERSON. This is the single most damaging logic flaw in the pipeline.

**How:** Split action item detection into two categories. Keep the full path for named assignees. Add a second path for sentences that pass the modal check but have no assignee — record them with `assignee: null` and omit the +2 assignee bonus in `_score_priority()`:

```python
if _has_any(s_lower, _ACTION_MODALS) and not _is_question(sentence):
    priority = _score_priority(s_lower, assignee, deadline, context_window)
    action_items.append({
        "description": sentence.strip(),
        "assignee": assignee,      # None if not found
        "deadline": deadline,
        "priority": priority,
        "recurring": False,
    })
```

**Impact:** Action items are no longer silently dropped when people are referred to by role instead of name. The output gains a meaningful "unassigned tasks" category. F1 score on action item evaluation increases substantially on any meeting that uses "we" or role references.

---

### T1.2 — Replace Whisper base with small (or medium for Arabic)

**What:** Change `WHISPER_MODEL_SIZE` default from `"base"` to `"small"`.

**Why:** Whisper base (74M parameters) has word error rates of 14–17% on accented or mildly noisy audio. The small model (244M parameters) cuts that to ~9–11% at approximately 1.4x the inference time on CPU. Every downstream agent consumes the transcript — errors compound through the full pipeline.

**How:** In `.env`:
```
WHISPER_MODEL_SIZE=small
```
For Arabic/Egyptian Arabic: `WHISPER_MODEL_SIZE=medium`. No code changes needed — the lazy-loader in `transcription_agent.py` handles it.

**Impact:** Meaningfully lower transcription error rates. Fewer wrong entities, fewer broken sentences, fewer missed action items caused by mangled text.

---

### T1.3 — Add Audio Preprocessing Before Transcription

**What:** Insert noise reduction and level normalisation in `input_agent.py` before passing audio to Whisper.

**Why:** Meeting recordings from laptops and phones have significant background noise and inconsistent levels. Whisper's `vad_filter=True` skips silence but does not clean noise within speech segments.

**How:** After `dest_path.write_bytes(file_bytes)` in `input_agent.py`:

```python
from pydub import AudioSegment, effects
import noisereduce as nr
import numpy as np

audio = AudioSegment.from_file(str(dest_path))
audio = effects.normalize(audio)
samples = np.array(audio.get_array_of_samples(), dtype=np.float32)
reduced = nr.reduce_noise(y=samples, sr=audio.frame_rate, prop_decrease=0.75)
clean_audio = audio._spawn(reduced.astype(np.int16).tobytes())
clean_path = dest_dir / f"preprocessed{ext}"
clean_audio.export(str(clean_path), format=ext.lstrip("."))
session["audio_path"] = str(clean_path)
```

Install: `pip install noisereduce`. Adds ~0.5–2 seconds per file.

**Impact:** Measurable reduction in transcription errors for office/home recordings. Particularly noticeable for phone microphone recordings.

---

### T1.4 — Make the Pipeline Asynchronous (Non-Blocking API)

**What:** Wrap `run_pipeline()` in `FastAPI BackgroundTasks`, return a `job_id` immediately, expose a polling endpoint.

**Why:** In `api/main.py:59`, `run_pipeline()` is called directly inside the async route handler. The HTTP worker is blocked for 30–120+ seconds for a long meeting. Reverse proxies with 60s timeouts will drop the connection before the pipeline finishes. The UI's `PipelineProgress` component already renders a progress bar — but it is purely cosmetic.

**How:**

```python
@app.post("/meetings/process")
async def process_meeting(file: UploadFile = File(...), background_tasks: BackgroundTasks):
    session_id = str(uuid.uuid4())
    file_bytes = await file.read()
    background_tasks.add_task(run_pipeline_background, session_id, file_bytes, file.filename)
    return {"session_id": session_id, "status": "processing"}

@app.get("/meetings/{session_id}/status")
def get_pipeline_status(session_id: str):
    row = database.get_meeting_by_session(session_id)
    return {"status": row["status"] if row else "not_found"}
```

In the UI, replace the single blocking `await api.processAudio(file)` call with a submit-then-poll loop: submit → get `session_id` → poll `/meetings/{id}/status` every 2 seconds → when `status === "complete"`, fetch the full result. The `meetings.status` column (`"processing"` / `"complete"`) already exists in the schema.

**Impact:** Server becomes non-blocking. Multiple uploads can queue simultaneously. UI progress bar becomes real. Large audio files no longer timeout HTTP clients.

---

### T1.5 — Upgrade Sentiment from Keyword Counting to Pre-Trained Classifier

**What:** Replace the bag-of-words positive/negative word sets in `perception_agent.py` with a transformer-based sentiment model.

**Why:** The current `_extract_sentiment()` counts exact token matches against 20+24 word sets. Fails on negation ("not a problem"), context-dependent meaning ("we're behind but that's fine"), and any sentence where emotion is carried by phrase structure. "I think we're going to miss this deadline completely" scores neutral.

**How:** Use `cardiffnlp/twitter-roberta-base-sentiment-latest` from HuggingFace:

```python
from transformers import pipeline as hf_pipeline
_sentiment_pipe = hf_pipeline(
    "sentiment-analysis",
    model="cardiffnlp/twitter-roberta-base-sentiment-latest"
)
```

Runs in under 50ms per segment on CPU. Understands negation and context. Maps to positive/negative/neutral labels directly. Fallback: `distilbert-base-uncased-finetuned-sst-2-english` (67MB, covers positive/negative).

**Impact:** Sentiment scores become meaningful. Per-segment sentiment view in the UI gains diagnostic value. Evaluation agent's sentiment accuracy metric becomes a real signal.

---

### T1.6 — Add a Ground Truth Auto-Generation Script

**What:** Build `tools/generate_ground_truth.py` — a CLI that takes an existing processed session and prompts the user to confirm or edit items to produce a valid `ground_truth.json` entry.

**Why:** The evaluation agent is skipped for every meeting because manually authoring `data/ground_truth.json` from scratch requires significant effort. As a result, the evaluation agent has never produced a score on any real meeting — its only use is against synthetic test cases.

**How:** Read `data/outputs/{session_id}/output.json`, display each detected entity/action/risk/decision interactively, let the user accept or reject each one. Accepted items become the `expected` block. Output appended to `data/ground_truth.json`. This takes approximately one day to write.

**Impact:** The evaluation agent starts producing scores on real meetings. The graduation demo can show measurable F1 scores. The system gains a self-bootstrapping quality loop.

---

## Tier 2 — Meaningful Upgrades (1–2 weeks each)

### T2.1 — Real Speaker Diarization with pyannote.audio

**What:** Replace the timing-gap heuristic in `_detect_speaker_turns()` with a proper speaker diarization model.

**Why:** The current implementation in `perception_agent.py:130-150` assigns a new speaker ID every time the gap between Whisper segments exceeds 1.5 seconds. This is silence detection, not diarization. A single person who pauses becomes two speakers. Two people speaking back-to-back become one speaker. The `speakers` database table, per-speaker word counts, and speaker turn UI are all built on this unreliable foundation.

**How:** Use `pyannote/speaker-diarization-3.1` from HuggingFace. Requires a one-time token acceptance (free). Approximately 1–2 seconds of compute per minute of audio on CPU:

```python
from pyannote.audio import Pipeline

_diarization_pipeline = Pipeline.from_pretrained(
    "pyannote/speaker-diarization-3.1",
    use_auth_token=os.getenv("HF_TOKEN"),
)

diarization = _diarization_pipeline(audio_path)
for turn, _, speaker in diarization.itertracks(yield_label=True):
    # turn.start, turn.end, speaker (e.g. "SPEAKER_00")
```

Align the diarization output with Whisper segments by finding the dominant speaker label within each segment's time window. Store `speaker_id` directly on each segment. Replace `_detect_speaker_turns()` entirely. No schema migration needed.

**Impact:** Speaker attribution becomes real. "Speaker 1 owns 67% of talk time" is meaningful. Action item assignee detection gains a fallback: if no PERSON name is found, attribute to the speaker who said it. The speaker turn view in the UI becomes a genuine meeting dynamics visualisation.

---

### T2.2 — Add Arabic NLP with CAMeL Tools

**What:** Add a language-conditional NLP branch in `perception_agent.py` that activates Arabic processing when `session["language"] == "ar"`.

**Why:** Arabic meetings are transcribed correctly by Whisper but ALL downstream agents return empty output. No entities, no topics, no action items, no risks, no decisions. This is the most strategically important limitation for a system intended for use in Egypt and the Arab world. Egyptian Arabic code-switching (mixing Arabic with English technical terms) means some partial results can emerge, but the system is fundamentally broken for Arabic-primary meetings.

**How:** Install `camel-tools` for Arabic NLP:
```
pip install camel-tools
```

CAMeL Tools provides a named entity recognizer, morphological analyzer, and tokenizer trained on Arabic text. For sentiment: `CAMeL-Lab/bert-base-arabic-camelbert-mix-sentiment` from HuggingFace provides 3-class Arabic sentiment at BERT accuracy levels.

```python
if language == "ar":
    session["entities"] = _extract_entities_arabic(raw_transcript)
    session["topics"] = _extract_topics_arabic(raw_transcript)
    session["sentiment"] = _extract_sentiment_arabic(raw_transcript, segments)
    return session
```

For `reasoning_agent.py`: add Arabic modal keywords (`سيقوم، يجب، ينبغي، لازم، ضروري`) and Arabic risk/decision keyword sets.

**Impact:** Arabic meetings become fully analyzed rather than silently passing through with empty output. This is the most practically significant upgrade for this project's real-world use case.

---

### T2.3 — Replace Rules-Based Summarisation with an LLM Summary Agent

**What:** Add a `summarization_agent` between `decision_agent` and `output_agent` in `pipeline.py` that uses an LLM to generate an abstractive meeting summary.

**Why:** The current `output_agent.py` generates a summary by concatenating bullet lists of whatever the rules-based agents extracted. There is no synthesis, no identification of the central narrative, no hierarchy of importance. A 60-minute meeting produces the same structural output as a 5-minute one. The system has zero LLM anywhere in its pipeline — the central architectural gap for a 2026 AI project.

**How:**

```python
import anthropic

client = anthropic.Anthropic()

def run(session: dict) -> dict:
    transcript = session["raw_transcript"]
    insights = session.get("insights", {})

    prompt = f"""You are a meeting analyst. Given this transcript and extracted data,
write a 3-5 sentence executive summary that captures the central purpose of the meeting,
the most important decision made, and the highest-priority action item.

Transcript: {transcript[:4000]}
Extracted action items: {insights.get("action_items", [])[:5]}
Key decisions: {insights.get("key_decisions", [])}

Write only the summary paragraph. Do not use bullet points."""

    message = client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=300,
        messages=[{"role": "user", "content": prompt}],
    )
    session["llm_summary"] = message.content[0].text
    return session
```

Use `claude-haiku-4-5` for cost and speed. `output_agent` places this paragraph at the top of the markdown summary, above the bullet lists. Fallback gracefully to the existing format when `ANTHROPIC_API_KEY` is not set.

**Impact:** The meeting summary output becomes readable and useful as a standalone artifact. The system shifts from "output dump" to "meeting intelligence." This is the most visible quality improvement in the final output — and the most academically significant claim for a graduation project.

---

### T2.4 — Upgrade Entity Recognition to en_core_web_trf (Transformer-Based)

**What:** Replace `en_core_web_sm` with `en_core_web_trf` in `perception_agent.py`.

**Why:** `en_core_web_sm` is a small CNN-based model with NER accuracy of ~82–85% F1 on meeting-domain text. The transformer-based `en_core_web_trf` uses a RoBERTa backbone and reaches ~90–92% F1. Since entity extraction feeds directly into action item assignee detection and context matching, lower entity recall compounds through the entire pipeline.

**How:** `pip install spacy[transformers]` and `python -m spacy download en_core_web_trf`. In `.env`:
```
SPACY_MODEL=en_core_web_trf
```
The `_load_nlp()` function handles it automatically. Note: `en_core_web_trf` is ~3–5x slower than `en_core_web_sm` on CPU. For a balanced trade-off: `en_core_web_md` (medium CNN, 43MB vs 12MB, ~88% F1, no speed regression).

**Impact:** Higher entity recall → more action items assigned → better context matching → more accurate recurring-item detection. Evaluation agent entity F1 score visibly increases.

---

### T2.5 — Vector-Based Context Search to Replace Entity String-Match Join

**What:** Replace the entity text overlap SQL join in `context_agent.py` with embedding-based semantic similarity search.

**Why:** `context_agent.py` currently finds related meetings by `WHERE e.text IN (...)` — exact string match. "AWS" and "Amazon Web Services" never link. "Sprint 12" and "Sprint 13" are considered equally related. Two meetings about the same project using slightly different terminology are never connected. The context window that feeds recurring item detection is therefore incomplete.

**How:** When a meeting is finalised, compute a `sentence-transformers` embedding of the raw transcript using `all-MiniLM-L6-v2` (22MB, fast CPU) and store as a BLOB in a new `embeddings` table. In `context_agent.py`, compute the current transcript's embedding, load all stored embeddings, compute cosine similarity, return top-5 most similar past meetings. For small databases, in-memory numpy cosine similarity is sufficient. For larger: `sqlite-vec` or `chromadb`.

**Impact:** Related meeting discovery becomes semantic rather than lexical. Context window is more accurate. The "N related past meetings" note in the summary becomes genuinely meaningful.

---

### T2.6 — Real Progress Events via Server-Sent Events

**What:** After making the pipeline async (T1.4), add per-stage progress emission via FastAPI Server-Sent Events so the UI progress bar reflects actual pipeline state.

**Why:** Even after T1.4, the UI can only poll for "processing" or "complete". The `PipelineProgress` component renders a fake animated bar. For a 20-minute meeting, the user sees a fake bar for 2+ minutes with no real information.

**How:** Add a progress status dict to `pipeline.py` keyed by `session_id`. Each agent call updates it. Add an SSE endpoint:

```python
@app.get("/meetings/{session_id}/progress")
async def progress_stream(session_id: str):
    async def generate():
        while True:
            status = PIPELINE_STATUS.get(session_id, {})
            yield f"data: {json.dumps(status)}\n\n"
            if status.get("stage") == "complete":
                break
            await asyncio.sleep(0.5)
    return StreamingResponse(generate(), media_type="text/event-stream")
```

In the React UI, replace the timer-driven fake progress with `new EventSource("/meetings/{id}/progress")`.

**Impact:** User sees exactly which agent is running. Transcription — the longest stage — has a visible indicator. Pipeline failures are reported with the failing agent name rather than a generic 500 error.

---

## Tier 3 — Major Extensions (1+ month each)

### T3.1 — Multi-User Authentication and Meeting Ownership

**What:** Add JWT-based authentication, user accounts, and meeting ownership.

**Why:** No authentication layer anywhere. Any user who reaches port 8001 sees all meetings. The database schema has no `user_id` on the `meetings` table. Required before any real deployment.

**How:** `python-jose` and `passlib` for JWT auth. Add `users` table: `id`, `email`, `hashed_password`, `created_at`. Add `user_id INTEGER REFERENCES users(id)` to `meetings`. Implement `POST /auth/register` and `POST /auth/token` endpoints. Add FastAPI `get_current_user` dependency on all protected routes. Filter all `GET /meetings` queries with `WHERE user_id = ?`. React side: login/register screen, JWT stored in `localStorage`, attached as `Bearer` header.

**Impact:** Multi-user deployment becomes possible. Required prerequisite for sharing, team workspaces, and cloud hosting.

---

### T3.2 — LLM-Powered Action Item and Risk Extraction

**What:** Replace `reasoning_agent.py`'s keyword and regex logic with an LLM extraction call using structured tool use.

**Why:** The keyword modal list produces both false positives ("it should be noted that") and false negatives (implicit assignments without modals: "John's handling the deployment"). The risk keyword list fires on casual speech. The LLM approach sends the transcript and asks for structured extraction with reasoning.

**How:** Use Claude's tool use feature to force structured JSON output:

```python
tools = [{
    "name": "extract_meeting_insights",
    "description": "Extract structured insights from a meeting transcript",
    "input_schema": {
        "type": "object",
        "properties": {
            "action_items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "description": {"type": "string"},
                        "assignee": {"type": "string"},
                        "deadline": {"type": "string"},
                        "confidence": {"type": "number"}
                    }
                }
            },
            "risks": {"type": "array", "items": {"type": "string"}},
            "key_decisions": {"type": "array", "items": {"type": "string"}},
            "open_questions": {"type": "array", "items": {"type": "string"}}
        }
    }
}]
```

For transcripts longer than 8000 tokens, chunk by speaker turn boundaries and merge results. Keep the existing `reasoning_agent.py` as `reasoning_agent_rules.py` — use it when `ANTHROPIC_API_KEY` is not set.

**Impact:** Action items no longer gated on PERSON entity detection. Risk detection stops firing on casual language. Implicit assignments, complex decisions, and genuine vs. rhetorical questions are correctly distinguished. The most impactful quality improvement across the insight layer.

---

### T3.3 — Real-Time Meeting Mode with WebSocket Streaming

**What:** Upgrade the live recording mode from poll-every-12-seconds partial transcript to WebSocket-based streaming with continuous speaker-attributed updates.

**Why:** The current live mode in `api/live.py` re-transcribes the full accumulated audio buffer every 12 seconds. The partial transcript is up to 12 seconds behind and jumps in large text blocks. Lowering `PARTIAL_INTERVAL_S` increases CPU load quadratically because the full buffer is re-processed each time.

**How:** Replace the polling loop with a WebSocket endpoint. Stream audio from the browser in 1-second PCM chunks via `navigator.mediaDevices.getUserMedia`. On the server, accumulate incoming chunks and pass through a sliding-window Whisper inference call (process last 30 seconds, return only new segments by comparing timestamps). Emit each new speaker turn immediately as a WebSocket message. Architecture requires:

1. FastAPI `WebSocket` route at `/live/stream/{session_id}`
2. Audio chunk accumulation in a thread-safe buffer per session
3. Whisper incremental transcription using the `initial_prompt` parameter for context continuity
4. pyannote diarization on the accumulated buffer every 30 seconds (from T2.1) to maintain speaker labels

**Impact:** Live meeting mode becomes genuinely real-time. Speaker labels appear as words are spoken. The live transcript panel shows a flowing conversation rather than a periodically replaced block. The highest-value demo feature for a graduation presentation.

---

### T3.4 — Production Deployment with Docker and PostgreSQL

**What:** Containerise with Docker Compose, migrate from SQLite to PostgreSQL, deploy to cloud (Railway, Render, or VPS).

**Why:** The system runs only on the developer's machine. `DB_PATH` is a local file path. Audio is stored in a relative directory. The Whisper model downloads to a local folder. None of these survive containerisation or cloud environments. PostgreSQL is required for concurrent writes — SQLite's write lock becomes a bottleneck once the pipeline is async (T1.4) and multiple users submit meetings simultaneously.

**How:**

`Dockerfile` for FastAPI:
```dockerfile
FROM python:3.11-slim
RUN apt-get update && apt-get install -y ffmpeg
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

`docker-compose.yml` with three services: `api` (FastAPI), `ui` (Vite build served by Nginx), `postgres`.

Migrate `core/database.py` to use `psycopg2` behind an environment-variable connection string. The schema SQL is already in portable subset SQL that runs on PostgreSQL without modification.

Migrate audio storage to S3-compatible object storage (AWS S3 or Cloudflare R2): replace `dest_path.write_bytes()` in `input_agent.py` with `boto3` upload. Replace `FileResponse` in export endpoint with a pre-signed URL redirect.

**Impact:** System can be shared with professors, peers, and external evaluators by URL. Multiple users can process meetings simultaneously. Audio files persist independently of the server process.

---

### T3.5 — BERTScore Evaluation and Automated Benchmark Harness

**What:** Replace Jaccard similarity in `evaluation_agent.py` with BERTScore, and build a `tools/benchmark.py` script that runs the pipeline against a full test suite.

**Why:** Jaccard similarity cannot recognize paraphrase ("we decided to go ahead" vs. "the team agreed to proceed") and is sensitive to vocabulary size. Evaluation agent scores are not reliable indicators of real pipeline quality — they measure exact wording similarity, not whether the right insight was captured.

**How:** Replace `_jaccard()` with BERTScore via the `bert-score` library:

```python
from bert_score import score as bert_score

def _bert_similarity(text1: str, text2: str) -> float:
    P, R, F1 = bert_score([text1], [text2], lang="en", verbose=False)
    return F1.item()
```

Use for both transcript matching and item-level comparison. `MATCH_THRESHOLD` and `ITEM_MATCH_THRESHOLD` constants remain but now operate on BERTScore F1 values.

Build `tools/benchmark.py` that: reads all cases from `ground_truth.json`, runs `run_pipeline()` for each, runs `evaluation_agent.run()`, aggregates per-case precision/recall/F1, outputs a markdown table to `reports/benchmark_{date}.md`.

Add GitHub Actions workflow to run `benchmark.py` on every push and publish the report as a workflow artifact.

**Impact:** Evaluation system becomes academically credible. BERTScore is a published NLP metric with peer-reviewed benchmarks. Benchmark harness enables regression detection. Turns the evaluation agent from a demo feature into a real quality assurance mechanism.

---

## Cross-Cutting Concerns

### Structured Logging

None of the nine agents emit structured logs. Add Python's `logging` module to each agent with consistent fields: `session_id`, `agent_name`, `duration_ms`, `items_extracted`. Enables diagnosing which agent is slow and which is failing silently.

### Error Isolation Per Agent

Currently, if any agent raises in `pipeline.py`, the entire pipeline fails and nothing is persisted. Wrap each agent call in try/except, write partial results to the database, mark the meeting status as `"partial"` with the failing agent name. `output_agent` should produce whatever it has rather than producing nothing.

### Configuration Management

Model names, thresholds, and file paths are scattered between code defaults and environment variables. Consolidate into a single `core/config.py` using `pydantic-settings` with explicit defaults and type validation. Makes the configuration surface visible and prevents silent fallbacks to weak models.

### Test Coverage for New Paths

When implementing T1.1 (action items without assignee), T1.4 (async pipeline), and T2.2 (Arabic NLP), ensure `tests/test_agents.py` and `tests/test_pipeline.py` cover these new code paths. These are the three highest-risk paths that could silently regress.

---

## Priority Summary

| ID | Change | Effort | Impact |
|---|---|---|---|
| T1.1 | Fix action item assignee gate | 2h | High — stops silent data loss |
| T1.2 | Upgrade Whisper to small | 5min | High — better transcription |
| T1.3 | Audio preprocessing | 1 day | Medium — cleaner input |
| T1.4 | Async pipeline | 1–2 days | High — unblocks server |
| T1.5 | Transformer sentiment | 1 day | Medium — real scores |
| T1.6 | Ground truth generator | 1 day | High — enables real evaluation |
| T2.1 | Real speaker diarization | 3–5 days | High — fixes fake speaker IDs |
| T2.2 | Arabic NLP | 1–2 weeks | Critical — Arabic is the target market |
| T2.3 | LLM summarization | 3–5 days | High — most visible output improvement |
| T2.4 | Transformer NER | 1 day | Medium — higher entity recall |
| T2.5 | Vector context search | 3–5 days | Medium — better related meetings |
| T2.6 | SSE progress events | 3–5 days | Medium — real progress bar |
| T3.1 | Auth + multi-user | 2–3 weeks | Required for deployment |
| T3.2 | LLM reasoning agent | 1–2 weeks | High — best extraction quality |
| T3.3 | WebSocket live mode | 3–4 weeks | High — best demo feature |
| T3.4 | Docker + PostgreSQL | 1–2 weeks | Required for deployment |
| T3.5 | BERTScore evaluation | 1–2 weeks | Medium — academic credibility |

---

*End of upgrade roadmap.*
