# Meeting Intelligence System

A fully offline, local multi-agent system that processes meeting audio and extracts structured intelligence: transcripts, entities, action items, risks, and summaries.

**No cloud APIs. No internet required after initial setup.**

---

## Architecture

Eight agents share a single `MeetingSession` dictionary. Each agent reads from it, adds its output keys, and passes it forward.

```
Input → Transcription → Perception → Memory → Context → Reasoning → Decision → Output
```

| Agent | Tool | What it does |
|---|---|---|
| Input | stdlib | Validates and saves uploaded audio |
| Transcription | Faster-Whisper | Offline speech-to-text with timestamps |
| Perception | spaCy | NER, topics, sentiment, speaker turns |
| Memory | SQLite | Persists all data to database |
| Context | SQLite | Finds related past meetings |
| Reasoning | Rule-based NLP | Extracts action items, risks, decisions |
| Decision | Logic | Decides which outputs to generate |
| Output | Markdown/JSON | Formats and writes final outputs |

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### 2. Models download automatically on first run

- **Whisper** `base` model (~150MB) downloads to `models/whisper/` on first transcription
- **spaCy** `en_core_web_sm` is installed via the command above

### 3. Run

```bash
bash run.sh
```

Or start manually:

```bash
# Terminal 1 — API
uvicorn api.main:app --port 8000

# Terminal 2 — UI
streamlit run frontend/app.py --server.port 8501
```

Open `http://localhost:8501` in your browser.

---

## Usage

1. Open the Streamlit UI at `http://localhost:8501`
2. Upload a `.wav`, `.mp3`, or `.m4a` meeting recording
3. Click **Process Meeting**
4. View the Summary, Transcript, Entities, and download exports

Past meetings appear in the left sidebar — click any to reload.

---

## Configuration

Edit `.env` to change model size, ports, or paths:

```
WHISPER_MODEL_SIZE=base     # tiny | base | small
WHISPER_DEVICE=cpu          # cpu | cuda
DB_PATH=data/meeting_intelligence.db
API_PORT=8000
STREAMLIT_PORT=8501
```

---

## Project Structure

```
meeting-intelligence/
├── agents/          8 agent modules
├── core/            pipeline.py · database.py · session.py
├── api/             FastAPI backend
├── frontend/        Streamlit UI
├── data/            audio files · outputs · SQLite DB
├── models/          Whisper + spaCy model weights
└── tests/           test scripts + sample audio
```

---

## API Endpoints

| Method | Route | Description |
|---|---|---|
| POST | `/meetings/process` | Upload audio, run full pipeline |
| GET | `/meetings` | List past meetings |
| GET | `/meetings/{id}` | Full meeting record |
| GET | `/meetings/{id}/transcript` | Transcript + segments |
| GET | `/meetings/{id}/actions` | Action items |
| GET | `/meetings/{id}/export` | Download file (`?format=markdown\|json`) |
| GET | `/health` | API health check |
