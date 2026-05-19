from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy

doc = Document()

# ── Page margins ──────────────────────────────────────────────────────────────
section = doc.sections[0]
section.page_width  = Inches(8.5)
section.page_height = Inches(11)
section.left_margin = section.right_margin = Inches(1.1)
section.top_margin  = section.bottom_margin = Inches(1)


# ── Colour palette ────────────────────────────────────────────────────────────
DARK_BLUE  = RGBColor(0x1A, 0x37, 0x6C)   # headings
MID_BLUE   = RGBColor(0x2E, 0x6D, 0xB4)   # sub-headings
ACCENT     = RGBColor(0xE8, 0x45, 0x3C)   # highlights
GREY       = RGBColor(0x55, 0x55, 0x55)   # body
CODE_BG    = RGBColor(0xF2, 0xF2, 0xF2)


# ── Helpers ───────────────────────────────────────────────────────────────────
def set_font(run, size=11, bold=False, italic=False, color=None):
    run.font.name = "Calibri"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    if color:
        run.font.color.rgb = color

def heading1(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after  = Pt(6)
    run = p.add_run(text)
    set_font(run, size=20, bold=True, color=DARK_BLUE)
    # bottom border
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), "1A376C")
    pBdr.append(bottom)
    pPr.append(pBdr)
    return p

def heading2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after  = Pt(4)
    run = p.add_run(text)
    set_font(run, size=14, bold=True, color=MID_BLUE)
    return p

def heading3(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after  = Pt(2)
    run = p.add_run(text)
    set_font(run, size=12, bold=True, color=DARK_BLUE)
    return p

def body(text, indent=0):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    if indent:
        p.paragraph_format.left_indent = Inches(indent * 0.25)
    run = p.add_run(text)
    set_font(run, size=11, color=GREY)
    return p

def bullet(text, level=0):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.left_indent = Inches(0.25 + level * 0.25)
    run = p.add_run(text)
    set_font(run, size=11, color=GREY)
    return p

def code_block(lines):
    for line in lines:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.left_indent = Inches(0.3)
        shading = OxmlElement("w:shd")
        shading.set(qn("w:val"), "clear")
        shading.set(qn("w:color"), "auto")
        shading.set(qn("w:fill"), "F2F2F2")
        p._p.get_or_add_pPr().append(shading)
        run = p.add_run(line if line else " ")
        run.font.name = "Courier New"
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
    doc.add_paragraph()

def note(text, label="NOTE"):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent  = Inches(0.3)
    p.paragraph_format.right_indent = Inches(0.3)
    p.paragraph_format.space_after  = Pt(6)
    label_run = p.add_run(f"{label}: ")
    set_font(label_run, size=10, bold=True, color=ACCENT)
    body_run = p.add_run(text)
    set_font(body_run, size=10, italic=True, color=GREY)

def divider():
    doc.add_paragraph()

def inline_code(paragraph, text):
    run = paragraph.add_run(text)
    run.font.name = "Courier New"
    run.font.size = Pt(10)
    run.font.color.rgb = RGBColor(0xC7, 0x25, 0x4E)


# ═══════════════════════════════════════════════════════════════════════════════
#  COVER PAGE
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_paragraph()
doc.add_paragraph()
doc.add_paragraph()

title_p = doc.add_paragraph()
title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
t = title_p.add_run("Meeting Intelligence System")
set_font(t, size=32, bold=True, color=DARK_BLUE)

sub_p = doc.add_paragraph()
sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
s = sub_p.add_run("Complete Technical Documentation")
set_font(s, size=16, italic=True, color=MID_BLUE)

doc.add_paragraph()
info_p = doc.add_paragraph()
info_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
i = info_p.add_run("University Intelligent Agents Course  |  2026  |  Fully Offline · Multi-Agent · Local AI")
set_font(i, size=11, color=GREY)

doc.add_page_break()


# ═══════════════════════════════════════════════════════════════════════════════
#  PART 1 — WHAT WE BUILT
# ═══════════════════════════════════════════════════════════════════════════════
heading1("Part 1 — What We Built")

body("The Meeting Intelligence System is a fully offline, local application that listens to meeting recordings — or live microphone input — and automatically extracts structured intelligence from them: a full transcript, named people and organisations, topics discussed, action items with assignees and deadlines, risks raised, key decisions made, and a formatted summary.")

body("The entire system runs on your personal computer. No audio, text, or data is ever sent to any external server or paid API service. Every model and every computation happens locally.")

heading2("The Two Input Modes")
bullet("Upload Mode (Phase 1): Drop a .wav, .mp3, .m4a, or .mp4 file into the browser interface. The system processes it and returns results.")
bullet("Live Microphone Mode (Phase 2): Click Start Recording directly in the browser. The system captures your microphone in real-time, shows a live transcript preview every 12 seconds, and processes everything when you click Stop.")

heading2("What the System Produces")
bullet("A full text transcript of the meeting with timestamps for each segment")
bullet("Named entities — every PERSON, ORGANISATION, DATE, and LOCATION mentioned")
bullet("Top topics ranked by frequency")
bullet("Action items — sentences where someone commits to doing something, with the assignee and deadline extracted automatically")
bullet("Risks and concerns — sentences that signal a problem, delay, or blocker")
bullet("Key decisions — moments where something was agreed or confirmed")
bullet("A formatted Markdown summary ready to share")
bullet("Downloadable exports in both .md and .json formats")
bullet("A persistent database of all past meetings, searchable by shared entities")

note("Everything described above — transcription, NLP analysis, reasoning, storage — happens entirely on your machine using free, open-source models. Zero API costs. Zero internet required after the one-time model download.")

doc.add_page_break()


# ═══════════════════════════════════════════════════════════════════════════════
#  PART 2 — CORE CONCEPTS
# ═══════════════════════════════════════════════════════════════════════════════
heading1("Part 2 — Core Concepts Explained")

heading2("What Is an AI Agent?")
body("In traditional software, you write one big program that does everything step by step. In an agent-based system, you split the work into specialised agents — small, focused programs that each do one job well.")
body("Think of it like a hospital. A receptionist takes your information. A nurse takes your vitals. A doctor diagnoses you. A pharmacist gives you medicine. Each person has a specific role. They pass information to the next person in the chain. No single person does everything.")
body("In our system, each agent is a Python function with a fixed contract: receive the shared meeting session dictionary, do its specific job, add its results back into the dictionary, and pass it forward. The agents never talk to each other directly — they communicate only through that shared dictionary.")

heading2("What Is a Pipeline?")
body("A pipeline is a sequence of processing steps where the output of one step becomes the input of the next. Like an assembly line in a factory — the car frame passes from station to station, and each station adds something new.")
body("Our pipeline has 8 stations (agents). The audio file enters at the Input Agent and exits at the Output Agent as a structured summary. Every agent along the way adds more intelligence to the session.")

heading2("What Is the Shared Session Dictionary?")
body("A dictionary in Python is a data structure that stores key-value pairs. Our MeetingSession dictionary is the single object that travels through all 8 agents. Each agent reads what it needs and writes what it produces into this one dictionary.")
code_block([
    "MeetingSession = {",
    '    "session_id":      "unique-id-for-this-meeting",',
    '    "audio_path":      "data/audio/.../original.wav",',
    '    "duration_s":      300.0,',
    '    "raw_transcript":  "Hello everyone. Today we discuss...",',
    '    "segments":        [{start, end, text}, ...],',
    '    "entities":        [{text, label, frequency}, ...],',
    '    "topics":          ["the budget", "the deadline", ...],',
    '    "speaker_turns":   [{speaker_id, start, end, text}, ...],',
    '    "insights":        {action_items, risks, decisions, ...},',
    '    "outputs":         {summary_md, file_paths},',
    "}",
])

heading2("What Is FastAPI?")
body("FastAPI is a Python framework for building web APIs (Application Programming Interfaces). An API is a way for two programs to talk to each other over HTTP — the same protocol your browser uses to load websites.")
body("In our system, FastAPI acts as the backend brain. It receives file uploads and microphone commands from the Streamlit interface, runs the 8-agent pipeline, and returns the results. FastAPI runs on port 8000 of your local machine.")
body("When Streamlit sends a POST request to http://localhost:8000/meetings/process with an audio file attached, FastAPI receives it, runs the pipeline, and sends back a JSON response with the full analysis.")

heading2("What Is Streamlit?")
body("Streamlit is a Python library for building browser-based interfaces without writing HTML or JavaScript. You write pure Python and Streamlit turns it into a web application running in your browser.")
body("In our system, Streamlit provides the visual interface — the file uploader, the Start/Stop recording buttons, the results tabs, the sidebar history, and the download buttons. It runs on port 8501 and communicates with the FastAPI backend over HTTP.")

heading2("What Is SQLite?")
body("SQLite is a database engine that stores all data in a single file on your hard drive. Unlike large database systems (PostgreSQL, MySQL) that require a separate server to run, SQLite is embedded directly into your Python application.")
body("We use SQLite to remember every meeting you process. After each session, the transcript, entities, action items, and summary are saved. When you upload a new recording, the Context Agent queries the database to find previous meetings that mentioned the same people or topics — giving the system a memory that grows over time.")

heading2("Did We Use Any Paid APIs or External Models?")
body("No. Zero paid APIs. Zero external services. Here is exactly where each capability comes from:")
bullet("Speech-to-text (transcription): Faster-Whisper — a free, open-source model by OpenAI, running entirely on your CPU")
bullet("Named entity recognition, topic extraction, sentiment: spaCy — a free, open-source NLP library with the en_core_web_sm model downloaded once to your machine")
bullet("Action item, risk, and decision extraction: Custom rule-based logic we wrote in Python — no model needed")
bullet("Storage: SQLite — Python's built-in database, no installation or account required")
bullet("No OpenAI API. No Google Cloud. No Azure. No Anthropic API. Nothing.")

note("The only internet connection required is the one-time download of the Whisper 'base' model (~150MB) and the spaCy 'en_core_web_sm' model (~12MB). After that, the system works with no internet connection indefinitely.")

doc.add_page_break()


# ═══════════════════════════════════════════════════════════════════════════════
#  PART 3 — TECH STACK
# ═══════════════════════════════════════════════════════════════════════════════
heading1("Part 3 — The Technology Stack")

heading2("Faster-Whisper")
body("Faster-Whisper is a reimplementation of OpenAI's Whisper speech recognition model, optimised to run faster on CPU using a technique called CTranslate2 quantisation.")
body("Whisper was trained by OpenAI on 680,000 hours of multilingual audio. It can transcribe speech in 99 languages and detect the language automatically. The 'base' model we use has 74 million parameters and produces excellent accuracy for clear speech.")
body("We configure it with compute_type='int8', which means the model weights are stored as 8-bit integers instead of 32-bit floats. This halves the memory usage and roughly doubles the speed with no meaningful loss in accuracy.")
body("The model downloads automatically to the models/whisper/ folder the first time it is needed. Every subsequent run uses the cached local copy.")
code_block([
    "from faster_whisper import WhisperModel",
    "",
    "model = WhisperModel('base', device='cpu', compute_type='int8',",
    "                     download_root='models/whisper/')",
    "",
    "segments, info = model.transcribe('audio.wav', vad_filter=True)",
    "# vad_filter=True skips silent parts automatically",
])

heading2("spaCy")
body("spaCy is an industrial-strength Natural Language Processing library for Python. It provides fast, accurate tools for analysing text.")
body("We use spaCy's en_core_web_sm model (small English model trained on web text) for three tasks:")
bullet("Named Entity Recognition (NER): Identifying and classifying named entities in text — PERSON (Ahmed), DATE (Friday), ORG (organisations), GPE (geographic locations), etc.")
bullet("Noun chunk extraction: Pulling out meaningful noun phrases ('the project deadline', 'the vendor') to use as topic candidates")
bullet("Sentence segmentation: Splitting the full transcript into individual sentences for per-sentence analysis")
body("spaCy does NOT perform sentiment analysis out of the box. For sentiment, we wrote our own keyword-based scorer using two lists of positive and negative words.")

heading2("SQLite (via Python stdlib)")
body("We use Python's built-in sqlite3 module — no third-party library required. SQLite stores all data in a single file: data/meeting_intelligence.db. We chose raw sqlite3 over an ORM (like SQLAlchemy) because it keeps the code transparent and easy to understand for a course project.")

heading2("FastAPI + Uvicorn")
body("FastAPI is the web framework that defines our API routes. Uvicorn is the ASGI server that actually runs it — think of FastAPI as the code and Uvicorn as the engine that serves it.")
body("We chose FastAPI over Flask because it automatically validates request/response types, generates API documentation at /docs, and handles async file uploads efficiently.")

heading2("Streamlit")
body("Streamlit re-renders the entire Python script from top to bottom every time the user interacts with any UI element. This is unusual compared to traditional web frameworks but makes it very fast to build interfaces without writing HTML or JavaScript.")
body("We store state between re-renders using st.session_state — a persistent dictionary that survives re-runs within the same browser session.")

heading2("sounddevice")
body("sounddevice is a Python library that provides bindings to PortAudio, a cross-platform audio I/O library. It lets us open the system microphone and capture audio samples in real time.")
body("We use it with a callback function that fires every 0.5 seconds, appending the captured audio chunk (a numpy array of float32 samples) to an in-memory list. When recording stops, we concatenate all chunks into one array and convert it to a WAV file in memory.")

heading2("numpy")
body("numpy is a Python library for numerical arrays. Audio captured by sounddevice arrives as numpy arrays of floating-point numbers representing sound pressure levels over time. We use numpy to concatenate audio chunks and convert float32 arrays to int16 (the format WAV files expect).")

doc.add_page_break()


# ═══════════════════════════════════════════════════════════════════════════════
#  PART 4 — SYSTEM ARCHITECTURE
# ═══════════════════════════════════════════════════════════════════════════════
heading1("Part 4 — System Architecture")

heading2("The Three-Layer Architecture")
body("The system is split into three independent layers that communicate over HTTP:")
bullet("Layer 1 — Frontend: Streamlit (port 8501). The browser-based interface. Pure Python UI.")
bullet("Layer 2 — Backend API: FastAPI (port 8000). The orchestration layer. Receives requests, runs the pipeline, returns results.")
bullet("Layer 3 — Data: SQLite database file. Persistent storage for all meetings.")
body("Both the frontend and backend run on your local machine. Streamlit calls FastAPI over HTTP just like any web client would — even though both are on the same computer. This separation means you could replace Streamlit with any other frontend (a mobile app, a CLI tool) without touching the backend.")

heading2("The 8-Agent Pipeline — Visual Flow")
code_block([
    "USER uploads file  OR  clicks Start Recording",
    "         |",
    "         v",
    "  FastAPI receives request",
    "         |",
    "         v",
    "  [1] INPUT AGENT",
    "       Validates file format (.wav/.mp3/.m4a/.mp4)",
    "       Saves audio to data/audio/{session_id}/",
    "       Reads duration from WAV header (or pydub for other formats)",
    "       Writes: audio_path, duration_s, file_format",
    "         |",
    "         v",
    "  [2] TRANSCRIPTION AGENT  (Faster-Whisper)",
    "       Loads audio file",
    "       Runs Whisper base model (100% local, CPU)",
    "       Auto-detects language",
    "       VAD filter skips silent portions",
    "       Writes: raw_transcript, segments [{start, end, text}]",
    "         |",
    "         v",
    "  [3] PERCEPTION AGENT  (spaCy)",
    "       Runs Named Entity Recognition on full transcript",
    "       Extracts noun chunks for topic candidates",
    "       Scores sentiment per segment (keyword matching)",
    "       Detects speaker turn changes from timestamp gaps",
    "       Writes: entities, topics, sentiment, speaker_turns",
    "         |",
    "         v",
    "  [4] MEMORY AGENT  (SQLite WRITE)",
    "       Inserts meeting record into meetings table",
    "       Inserts full transcript + segments JSON into transcripts table",
    "       Inserts all entities into entities table",
    "       Inserts speaker statistics into speakers table",
    "       Writes: meeting_id (the database primary key)",
    "         |",
    "         v",
    "  [5] CONTEXT AGENT  (SQLite READ)",
    "       Queries entities table for past meetings sharing same entity text",
    "       Retrieves their summaries from summaries table",
    "       Builds context_window list of related past meetings",
    "       Writes: context_window",
    "         |",
    "         v",
    "  [6] REASONING AGENT  (Rule-based NLP)",
    "       Scans each sentence for modal verbs + PERSON entity -> action items",
    "       Scans for risk keywords -> risks list",
    "       Scans for decision words -> key_decisions list",
    "       Scans for questions -> open_questions list",
    "       Writes: insights {action_items, risks, key_decisions, open_questions}",
    "         |",
    "         v",
    "  [7] DECISION AGENT  (Logic)",
    "       Checks insights — are there action items? risks? decisions?",
    "       Checks duration — is meeting > 5 min? (include full transcript)",
    "       Writes: decision_manifest {what to generate}",
    "         |",
    "         v",
    "  [8] OUTPUT AGENT",
    "       Builds formatted Markdown summary from insights + manifest",
    "       Saves summary.md to data/outputs/{session_id}/",
    "       Saves output.json to data/outputs/{session_id}/",
    "       Inserts action_items into action_items table",
    "       Inserts summary into summaries table",
    "       Updates meeting status to 'complete'",
    "       Writes: outputs {summary_md, file_paths}",
    "         |",
    "         v",
    "  FastAPI returns complete JSON response",
    "         |",
    "         v",
    "  Streamlit renders results in 4 tabs",
])

heading2("The Agent Contract — Why Every Agent Looks the Same")
body("Every agent (except Input and Mic) follows this exact function signature:")
code_block([
    "def run(session: dict) -> dict:",
    "    # 1. Read what this agent needs from session",
    "    # 2. Do the work",
    "    # 3. Write results back into session",
    "    # 4. Return the updated session",
    "    return session",
])
body("This consistency means the pipeline in core/pipeline.py becomes trivially simple — just a chain of function calls. Adding a new agent means writing one new file with a run() function, then adding one line to pipeline.py. Removing an agent means deleting one line. The architecture is built to be extended.")

doc.add_page_break()


# ═══════════════════════════════════════════════════════════════════════════════
#  PART 5 — EVERY FILE EXPLAINED
# ═══════════════════════════════════════════════════════════════════════════════
heading1("Part 5 — Every File in the Project Explained")

heading2("Root Level Files")

heading3(".env")
body("A configuration file that stores environment variables — settings that control how the system behaves without hardcoding them into the Python files. Any value that might change between machines (ports, paths, model sizes) lives here.")
code_block([
    "WHISPER_MODEL_SIZE=base      # tiny | base | small",
    "WHISPER_DEVICE=cpu           # cpu | cuda (if you have a GPU)",
    "AUDIO_DIR=data/audio         # where uploaded audio is saved",
    "OUTPUT_DIR=data/outputs      # where summaries and exports are saved",
    "DB_PATH=data/meeting_intelligence.db",
    "SPACY_MODEL=en_core_web_sm",
    "API_PORT=8000",
    "STREAMLIT_PORT=8501",
])
body("The python-dotenv library reads this file at startup and makes all values available via os.getenv('KEY_NAME').")

heading3("requirements.txt")
body("Lists every third-party Python library the project needs, with pinned version numbers. Running 'pip install -r requirements.txt' installs all of them at once. Version pinning ensures the project works identically on any machine.")

heading3("run.bat")
body("A Windows batch script that starts both services with one double-click. It first kills any existing process on ports 8000 and 8501 (to avoid the 'address already in use' error), starts FastAPI in the background, waits 3 seconds for it to be ready, starts Streamlit, waits 4 more seconds, then opens the browser automatically at http://localhost:8501.")

heading3("PROJECT.md")
body("The complete architecture design document written before coding began. It contains the database schema, agent contracts, endpoint definitions, and the 10-step build plan. Serves as the project blueprint.")

divider()
heading2("The agents/ Folder")
body("Each file in this folder is one agent. All agents are Python modules with a run() function. They never import from each other — dependencies only flow through the session dictionary.")

heading3("agents/input_agent.py")
body("The entry point of the pipeline. Its job is to accept the raw audio file bytes and make them accessible to the rest of the pipeline.")
body("What it does step by step:")
bullet("Checks the file extension against the allowed set: .wav, .mp3, .m4a, .mp4, .ogg, .flac")
bullet("Raises a ValueError with a clear message if the format is not supported — FastAPI catches this and returns a 422 HTTP error to the UI")
bullet("Creates a folder at data/audio/{session_id}/ and saves the file as original.{ext}")
bullet("Reads the duration: for .wav files it uses Python's built-in wave module (no dependencies); for other formats it tries pydub (which needs ffmpeg); if that fails, duration stays 0.0 and the Transcription Agent fills it in from Whisper's output")
bullet("Writes three keys into session: audio_path, file_format, duration_s")

heading3("agents/transcription_agent.py")
body("The most computationally expensive agent. Converts audio to text using Faster-Whisper.")
body("Key design decisions:")
bullet("The model is loaded lazily (only on first call) and cached in a module-level variable _model. This means the 150MB model loads into memory once and stays there for the lifetime of the server process — subsequent requests transcribe instantly without reloading.")
bullet("vad_filter=True tells Whisper to use Voice Activity Detection — it automatically identifies and skips silent portions of the audio, producing cleaner segments and faster transcription.")
bullet("language=None means Whisper auto-detects the language. It returns a language code ('en', 'ar', etc.) which the pipeline stores.")
bullet("Each segment has a start time, end time, and text. These timestamps are used by the Perception Agent for speaker turn detection and displayed in the Transcript tab of the UI.")
bullet("If duration_s is still 0.0 (non-WAV file where pydub failed), it is updated from info.duration — Whisper always knows how long the audio is.")

heading3("agents/perception_agent.py")
body("The linguistic analysis agent. It reads the raw transcript and extracts structured information using spaCy.")
body("Named Entity Recognition: spaCy processes the full transcript and identifies spans of text that belong to named categories:")
bullet("PERSON — people's names (Ahmed, Sarah)")
bullet("ORG — companies and organisations (Google, the Finance Department)")
bullet("DATE — dates and time expressions (Friday, next quarter, April 2026)")
bullet("GPE — countries, cities, regions (Cairo, Egypt)")
bullet("And many others: MONEY, PERCENT, TIME, etc.")
body("For each unique entity, the agent records its text, label, how many times it appears (frequency), and the full sentence it first appeared in (context). These are stored in the entities list in the session.")
body("Topic extraction: spaCy's noun chunk parser identifies meaningful noun phrases in the text. The agent counts their frequency and returns the top 10 as the topics list. Short phrases and stopwords are filtered out.")
body("Sentiment scoring: spaCy does not include a sentiment analyser, so we built one using two Python sets — a set of positive words (good, agreed, confirmed, resolved...) and a set of negative words (risk, delay, block, problem, concern...). For each segment, the agent counts how many words match each set and labels the segment positive, negative, or neutral.")
body("Speaker turn detection: This is a heuristic — a rule-based approximation rather than actual speaker identification. When the gap between two consecutive Whisper segments is longer than 1.5 seconds, the agent assumes a new speaker has started talking and increments the speaker counter. This works reasonably well for recordings where speakers don't talk over each other. True speaker diarisation (identifying who said what) would require a specialised model like pyannote-audio.")

heading3("agents/memory_agent.py")
body("The persistence agent. It takes everything the pipeline has produced so far and writes it to the SQLite database.")
body("It runs BEFORE the Context Agent deliberately. The current meeting must be stored first so that future meetings can find it when searching for related content.")
body("What it writes:")
bullet("One row in the meetings table: session_id, auto-generated title (taken from the top topic), duration, language, audio path, status='processing'")
bullet("One row in the transcripts table: full raw text, segments as a JSON string, word count")
bullet("One row per speaker in the speakers table: label ('Speaker 1', 'Speaker 2'), turn count, total word count")
bullet("One row per entity in the entities table: text, label, frequency, context sentence")
body("It writes the database primary key (meeting_id) back into the session. Every subsequent agent that writes to the database uses this ID to link their data to the correct meeting.")

heading3("agents/context_agent.py")
body("The memory retrieval agent. It makes the system aware of its history.")
body("For each entity in the current meeting, it queries the entities table to find past meetings that mentioned the same entity text. For example: if 'Ahmed' appears in the current meeting, the Context Agent finds every past meeting where 'Ahmed' also appeared and retrieves those meetings' summaries.")
body("The results are assembled into the context_window list — a list of dictionaries, each containing the past meeting's title, date, the shared entity that connected them, and a 300-character excerpt of that meeting's summary.")
body("On the very first meeting you process, context_window is an empty list — there are no past meetings to reference. The system handles this gracefully. As you process more meetings, the context grows richer.")
body("The Output Agent uses context_references (the count of related past meetings) to add a note at the bottom of the summary: '2 related past meetings found in memory.'")

heading3("agents/reasoning_agent.py")
body("The intelligence extraction agent. This is where the system goes beyond simple transcription and actually understands what happened in the meeting.")
body("This agent uses NO machine learning model. It is entirely rule-based, using Python string matching and the entity information from the Perception Agent. This was a deliberate design choice — for a course project, rule-based reasoning is more transparent, faster, and more instructive than calling a language model.")
body("Action item detection: A sentence is classified as an action item if it contains a modal verb from our set (will, shall, should, must, need, going to) AND contains a PERSON entity. The PERSON entity becomes the assignee. Any DATE entity in the same sentence becomes the deadline. The requirement for a PERSON entity prevents false positives like 'Today we need to discuss...' from becoming action items.")
body("Risk detection: A sentence is flagged as a risk if it contains any word from our risk keyword set: risk, delay, block, problem, issue, concern, fail, behind, late, stuck, critical, urgent, etc.")
body("Decision detection: A sentence is flagged as a key decision if it contains words like decided, agreed, confirmed, approved, going with, finalized.")
body("Question detection: Any sentence ending in '?' or containing 'unclear', 'tbd', 'to be decided' is flagged as an open question.")

heading3("agents/decision_agent.py")
body("The lightest agent — pure conditional logic. It reads the insights dictionary and decides what the Output Agent should generate. This creates a clean separation between 'what did we find?' (Reasoning) and 'what should we produce?' (Decision).")
code_block([
    "generate_summary:            always True",
    "generate_actions:            True if action_items list is not empty",
    "generate_risks:              True if risks list is not empty",
    "generate_decisions:          True if key_decisions list is not empty",
    "generate_questions:          True if open_questions list is not empty",
    "include_full_transcript:     True only if duration > 5 minutes",
    "export_formats:              always ['markdown', 'json']",
])
body("For example: if a meeting had no action items, the Action Items section is omitted from the summary entirely rather than showing an empty table.")

heading3("agents/output_agent.py")
body("The final agent. It takes everything in the session and produces human-readable output.")
body("Markdown summary: Built as a Python string using the decision manifest to decide which sections to include. The title comes from the first topic. The date and duration appear in the header. Sections are only written if their corresponding decision_manifest flag is True.")
body("JSON export: A structured dictionary containing the complete session data — transcript, entities, insights, speaker turns — written to output.json. This is the machine-readable version useful for integration with other tools.")
body("Database writes: Inserts the formatted summary into the summaries table, inserts action items into the action_items table, and updates the meeting status from 'processing' to 'complete'.")
body("File output: Both files are saved to data/outputs/{session_id}/ on disk. The file paths are returned in the outputs dictionary so the FastAPI endpoint can serve them for download.")

heading3("agents/mic_agent.py")
body("The live microphone recording agent — the heart of Phase 2.")
body("Recording: It uses sounddevice to open an InputStream from the system's default microphone. A callback function fires every 0.5 seconds with a new block of audio samples (a numpy float32 array). Each block is appended to an in-memory list. A separate recording state dictionary tracks whether recording is active, the accumulated chunks, and the current duration.")
body("Thread safety: The recording runs in a background thread (Python's threading.Thread) so it does not block the FastAPI server from responding to other requests while the microphone is open.")
body("Stop and export: When stop_recording() is called, the recording flag is set to False, the thread finishes naturally within 0.6 seconds, and all audio chunks are concatenated into a single numpy array. The array is converted from float32 to int16 (the WAV format), written to an in-memory BytesIO buffer, and returned as bytes — exactly the same format as a file upload. This means the rest of the pipeline (Transcription, Perception, Memory, etc.) receives identical input regardless of whether the audio came from a file or the microphone.")
body("Partial transcript: A separate background thread (started by the API's /live/start endpoint) wakes up every 12 seconds while recording is active, takes the current accumulated audio array, and passes it to the Faster-Whisper model for a quick preview transcription. The result is stored in the recording state and returned by the /live/status endpoint, which the Streamlit UI polls every 2 seconds.")

divider()
heading2("The core/ Folder")
body("The core layer contains the infrastructure that agents depend on but do not own. Agents never import from api/ or frontend/. They only import from core/.")

heading3("core/session.py")
body("Defines the new_session() factory function — the only place in the codebase where a MeetingSession dictionary is created. It returns a clean, fully initialised dictionary with every key set to its default empty value.")
body("Why this matters: if agents created their own session dicts, a typo in a key name (say, 'raw_transcritp') would be a silent bug — the key would exist in one agent's output but not be found by the next. The factory function is the single source of truth for the session structure.")

heading3("core/database.py")
body("The single point of contact between the Python codebase and SQLite. No agent writes raw SQL — they all call the helper functions defined here. This means if we ever changed the database (e.g., switched from SQLite to PostgreSQL), we would only need to change this one file.")
body("create_schema(): Called at FastAPI startup. Uses CREATE TABLE IF NOT EXISTS statements, so it is safe to call every time the server starts — it only creates tables if they don't already exist.")
body("The helper functions (insert_meeting, insert_transcript, insert_entities, etc.) each open a connection, execute one or more SQL statements, commit, and close. SQLite handles concurrent access safely for single-user local use.")
body("find_meetings_by_entity(): The most interesting query — used by the Context Agent. It joins the meetings and entities tables to find past completed meetings that share an entity text with the current session, excluding the current meeting itself.")
code_block([
    "SELECT DISTINCT m.id, m.session_id, m.title, m.created_at",
    "FROM meetings m",
    "JOIN entities e ON e.meeting_id = m.id",
    "WHERE e.text = ?",
    "  AND m.status = 'complete'",
    "  AND m.id != ?",
])

heading3("core/pipeline.py")
body("The orchestrator. It imports all 8 agents and calls them in sequence. This is the simplest file in the project by design — if you understand this file, you understand the system.")
code_block([
    "def run_pipeline(file_bytes: bytes, filename: str) -> dict:",
    "    session = new_session(str(uuid.uuid4()))",
    "    session = input_agent.run(session, file_bytes, filename)",
    "    session = transcription_agent.run(session)",
    "    session = perception_agent.run(session)",
    "    session = memory_agent.run(session)",
    "    session = context_agent.run(session)",
    "    session = reasoning_agent.run(session)",
    "    session = decision_agent.run(session)",
    "    session = output_agent.run(session)",
    "    return session",
])
body("The FastAPI endpoint calls run_pipeline() with the uploaded file bytes and filename. The Streamlit UI never calls pipeline.py directly — it only communicates with FastAPI over HTTP.")

divider()
heading2("The api/ Folder")

heading3("api/main.py")
body("The FastAPI application. Defines all HTTP routes for file upload and history retrieval. On startup, it calls create_schema() to ensure the database exists. It imports the live router from api/live.py and registers it.")
body("The POST /meetings/process endpoint is the most important: it receives the uploaded file, reads its bytes, calls run_pipeline(), and returns the complete session result as JSON. The timeout on the Streamlit side is set to 600 seconds (10 minutes) to accommodate long recordings.")
body("The GET /meetings endpoint returns the list of past meetings for the sidebar. GET /meetings/{session_id} returns the full record including transcript, actions, and summary. GET /meetings/{session_id}/export streams the file for download.")

heading3("api/live.py")
body("A FastAPI APIRouter (sub-application) that handles the three live microphone endpoints:")
bullet("POST /live/start: Generates a new session_id, calls mic_agent.start_recording(), and launches a background thread (_partial_transcribe_loop) that wakes up every 12 seconds to generate a preview transcript from the accumulated audio.")
bullet("GET /live/status/{session_id}: Returns the current recording state — is it still recording? how many seconds captured? what does the partial transcript say so far? The Streamlit UI polls this endpoint every 2 seconds while recording is active.")
bullet("POST /live/stop/{session_id}: Calls mic_agent.stop_recording() which returns WAV bytes, then passes those bytes directly to run_pipeline() — the same function used for file uploads. The live recording and upload modes share 100% of the same downstream pipeline.")

heading3("api/models.py")
body("Pydantic models for response type validation. Pydantic is FastAPI's data validation library — it ensures that response objects have the correct types and structure before being serialised to JSON.")

divider()
heading2("The frontend/ Folder")

heading3("frontend/app.py")
body("The complete Streamlit interface. The script is structured in this order:")
bullet("1. Load environment variables, set page config (title, icon, layout)")
bullet("2. Render the sidebar: fetch past meetings from GET /meetings, render each as a clickable button")
bullet("3. Handle history loading: if a meeting was clicked in the sidebar, fetch its full data from GET /meetings/{id} and store in session state")
bullet("4. Render the two main tabs: 'Upload Recording' and 'Live Recording'")
bullet("5. Render the shared results panel if a result exists in session state")
body("The live recording tab uses time.sleep(2) + st.rerun() to create a polling loop that updates the duration counter and partial transcript every 2 seconds while recording is active. This is Streamlit's standard pattern for real-time updates — there is no WebSocket; the page simply rerenders itself on a timer.")
body("Session state keys used:")
bullet("result: the complete pipeline output dictionary, set after successful processing")
bullet("loaded_session: the session_id of a meeting clicked in the sidebar history")
bullet("live_session_id: the session_id of an active microphone recording")
bullet("live_start_time: the timestamp when recording began (for duration display)")

divider()
heading2("The data/ Folder")
body("Created automatically by the system. Never edited manually.")
bullet("data/audio/{session_id}/original.{ext} — the uploaded or recorded audio file")
bullet("data/outputs/{session_id}/summary.md — the formatted Markdown summary")
bullet("data/outputs/{session_id}/output.json — the full JSON export")
bullet("data/meeting_intelligence.db — the SQLite database file containing all 6 tables")

divider()
heading2("The models/ Folder")
body("Stores the downloaded model weights. Created automatically on first transcription.")
bullet("models/whisper/ — Faster-Whisper base model weights (~150MB)")
bullet("models/spacy/ — spaCy model is installed into the Python environment (not this folder)")

divider()
heading2("The tests/ Folder")

heading3("tests/test_agents.py")
body("14 unit tests covering individual agents in isolation. Each test creates a minimal session, calls one agent's run() function, and asserts the expected output. Tests include:")
bullet("Input agent: accepts valid WAV, rejects unsupported formats, handles empty files")
bullet("Perception agent: extracts PERSON entities, extracts DATE entities, scores negative sentiment, extracts topics, detects speaker turn changes")
bullet("Reasoning agent: finds action items with PERSON entity, finds risks, finds decisions, does NOT create false positives for modal verbs without a PERSON entity")
bullet("Decision agent: enables action output when actions exist, enables full transcript for long meetings")

heading3("tests/test_pipeline.py")
body("4 integration tests that run the complete 8-agent pipeline on a real audio file:")
bullet("Pipeline returns a complete session with all required keys populated")
bullet("All data is correctly persisted to the SQLite database with status='complete'")
bullet("Output files (summary.md and output.json) exist on disk after processing")
bullet("Context Agent finds related past meetings when the same recording is processed twice")

doc.add_page_break()


# ═══════════════════════════════════════════════════════════════════════════════
#  PART 6 — THE DATABASE SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════
heading1("Part 6 — The Database Schema")

body("The database has 6 tables. Every table except meetings references meetings via a foreign key on meeting_id. This is called a relational schema — data is not duplicated; instead, tables are linked by IDs.")

heading2("meetings — The Master Record")
code_block([
    "id          INTEGER  Primary key, auto-incremented",
    "session_id  TEXT     UUID generated by Python — unique per pipeline run",
    "title       TEXT     Auto-generated from the top topic ('The Project Deadline')",
    "created_at  DATETIME Auto-set to current timestamp on insert",
    "duration_s  REAL     Audio length in seconds (float)",
    "language    TEXT     ISO language code detected by Whisper ('en', 'ar', etc.)",
    "audio_path  TEXT     Relative path to the saved audio file",
    "status      TEXT     'processing' during pipeline, 'complete' when Output Agent finishes",
])

heading2("transcripts — The Full Text")
code_block([
    "id          INTEGER  Primary key",
    "meeting_id  INTEGER  Foreign key → meetings.id",
    "raw_text    TEXT     Full concatenated transcript string",
    "segments    TEXT     JSON array: [{start, end, text}, ...]",
    "word_count  INTEGER  Total words in the transcript",
    "created_at  DATETIME",
])

heading2("speakers — Speaker Statistics")
code_block([
    "id          INTEGER  Primary key",
    "meeting_id  INTEGER  Foreign key → meetings.id",
    "label       TEXT     'Speaker 1', 'Speaker 2', etc.",
    "turn_count  INTEGER  How many times this speaker spoke",
    "word_count  INTEGER  Total words spoken by this speaker",
])

heading2("entities — Named Entities")
code_block([
    "id          INTEGER  Primary key",
    "meeting_id  INTEGER  Foreign key → meetings.id",
    "text        TEXT     The entity string ('Ahmed', 'Friday', 'Cairo')",
    "label       TEXT     The entity type ('PERSON', 'DATE', 'GPE', etc.)",
    "frequency   INTEGER  How many times it appeared in the meeting",
    "context     TEXT     The full sentence where it first appeared",
])
note("The entities table has an index on the text column (idx_entities_text) because the Context Agent queries it by entity text on every pipeline run. Without the index, SQLite would do a full table scan; with it, lookup is near-instant.")

heading2("action_items — Extracted Tasks")
code_block([
    "id           INTEGER  Primary key",
    "meeting_id   INTEGER  Foreign key → meetings.id",
    "description  TEXT     The full sentence containing the action",
    "assignee     TEXT     The PERSON entity found in the same sentence (nullable)",
    "deadline     TEXT     The DATE entity found in the same sentence (nullable)",
    "status       TEXT     'open' (default) or 'done'",
    "created_at   DATETIME",
])

heading2("summaries — Generated Summaries")
code_block([
    "id           INTEGER  Primary key",
    "meeting_id   INTEGER  Foreign key → meetings.id",
    "summary_md   TEXT     The complete Markdown-formatted summary",
    "key_topics   TEXT     JSON array of top topic strings",
    "risks        TEXT     JSON array of risk sentences",
    "created_at   DATETIME",
])

doc.add_page_break()


# ═══════════════════════════════════════════════════════════════════════════════
#  PART 7 — PHASE 1 vs PHASE 2
# ═══════════════════════════════════════════════════════════════════════════════
heading1("Part 7 — Phase 1 vs Phase 2")

heading2("Phase 1 — File Upload (Recorded Mode)")
body("The user uploads an existing audio file through the browser. The file bytes travel from Streamlit → FastAPI → Input Agent → ... → Output Agent → back to Streamlit as JSON.")
body("Best for: processing recordings of past meetings, Zoom/Teams exports, voice memos.")

heading2("Phase 2 — Live Microphone (Real-time Mode)")
body("The user clicks Start Recording in the browser. The microphone on the server machine (the same machine running FastAPI) opens via sounddevice. Audio is captured in 0.5-second chunks stored in memory.")
body("Every 12 seconds, a background thread takes all accumulated audio and runs a quick Whisper transcription to generate a preview. The Streamlit UI polls the /live/status endpoint every 2 seconds and displays the latest preview.")
body("When the user clicks Stop, the recording stops, all audio chunks are concatenated into a WAV file in memory, and that WAV data is passed directly to run_pipeline() — the same function used for uploaded files. The rest of the pipeline (Transcription through Output) is 100% identical for both phases.")

heading2("What Changed Between Phase 1 and Phase 2")
bullet("New file: agents/mic_agent.py — microphone capture logic")
bullet("New file: api/live.py — three new API endpoints")
bullet("Modified: api/main.py — registered the live router")
bullet("Modified: frontend/app.py — added the Live Recording tab with polling")
bullet("Everything else: unchanged — same agents, same database, same outputs")

note("This is the power of the pipeline architecture. Adding a new input source (microphone) required zero changes to any of the 8 agents or the database schema. Only the input collection and the API layer needed new code.")

doc.add_page_break()


# ═══════════════════════════════════════════════════════════════════════════════
#  PART 8 — COMPLETE REQUEST LIFECYCLES
# ═══════════════════════════════════════════════════════════════════════════════
heading1("Part 8 — What Happens When You Process a Meeting")

heading2("File Upload — Step by Step")
code_block([
    "1.  User selects a file in Streamlit and clicks 'Process Meeting'",
    "2.  Streamlit reads the file into memory and sends a POST request to",
    "    http://localhost:8000/meetings/process",
    "    with the file bytes as multipart form data",
    "3.  FastAPI receives the request, reads the bytes, calls run_pipeline()",
    "4.  Input Agent saves the file to data/audio/{uuid}/original.wav",
    "5.  Transcription Agent loads Faster-Whisper (from cache), transcribes,",
    "    returns segments with timestamps",
    "6.  Perception Agent runs spaCy, extracts entities/topics/sentiment/turns",
    "7.  Memory Agent writes to SQLite — meeting + transcript + entities + speakers",
    "8.  Context Agent queries SQLite for past meetings sharing entities",
    "9.  Reasoning Agent scans sentences for actions/risks/decisions",
    "10. Decision Agent sets flags for what to generate",
    "11. Output Agent writes summary.md + output.json, updates SQLite",
    "12. FastAPI serialises the session dict to JSON and sends response",
    "13. Streamlit receives the JSON, stores in session_state, calls st.rerun()",
    "14. Streamlit re-renders — results appear in the 4 tabs",
    "15. Sidebar also updates because st.rerun() re-fetches GET /meetings",
])

heading2("Live Recording — Step by Step")
code_block([
    "1.  User clicks 'Start Recording' in the Live Recording tab",
    "2.  Streamlit sends POST http://localhost:8000/live/start",
    "3.  FastAPI generates a session_id, calls mic_agent.start_recording()",
    "4.  mic_agent opens the system microphone via sounddevice in a background thread",
    "5.  A second background thread starts the 12-second partial transcription loop",
    "6.  FastAPI returns {session_id, status: 'recording'} to Streamlit",
    "7.  Streamlit stores session_id and enters a 2-second polling loop:",
    "    a. Sleep 2 seconds",
    "    b. GET /live/status/{session_id}",
    "    c. Display duration counter and partial transcript",
    "    d. st.rerun() → repeat",
    "8.  User clicks 'Stop & Process'",
    "9.  Streamlit sends POST http://localhost:8000/live/stop/{session_id}",
    "10. mic_agent sets recording=False, thread finishes, chunks concatenated",
    "11. WAV bytes passed to run_pipeline() — same 8 agents as file upload",
    "12. Results returned to Streamlit exactly as in the upload flow",
])

doc.add_page_break()


# ═══════════════════════════════════════════════════════════════════════════════
#  PART 9 — GLOSSARY
# ═══════════════════════════════════════════════════════════════════════════════
heading1("Part 9 — Glossary of Terms")

terms = [
    ("Agent", "A specialised, single-purpose program that performs one task in a larger system. In this project, each agent is a Python function that reads from and writes to the shared session dictionary."),
    ("API (Application Programming Interface)", "A defined way for two programs to communicate. Our FastAPI backend exposes HTTP endpoints that Streamlit calls to trigger processing and retrieve results."),
    ("ASR (Automatic Speech Recognition)", "The technology of converting spoken audio into text. Our ASR engine is Faster-Whisper."),
    ("CTranslate2", "The inference engine used by Faster-Whisper. It converts model weights to efficient integer formats (INT8) and runs them faster on CPU than the original PyTorch implementation."),
    ("Entity", "In NLP, a named entity is a real-world object referenced in text — a person, organisation, date, place, etc. spaCy's Named Entity Recogniser identifies these automatically."),
    ("FastAPI", "A modern Python web framework for building HTTP APIs. Faster and more type-safe than Flask."),
    ("Foreign Key", "A database column that references the primary key of another table. Our meeting_id columns in transcripts, entities, etc. are foreign keys that link records to the meetings table."),
    ("HTTP", "HyperText Transfer Protocol — the communication standard used for web traffic. Streamlit and FastAPI communicate using HTTP even though both run on the same machine."),
    ("INT8 Quantisation", "A technique that reduces model weight precision from 32-bit floats to 8-bit integers. Halves memory usage and speeds up inference with minimal accuracy loss."),
    ("JSON (JavaScript Object Notation)", "A text format for structured data. FastAPI returns all responses as JSON. Looks like: {\"key\": \"value\", \"list\": [1, 2, 3]}."),
    ("Latency", "The time delay between making a request and receiving a response. Whisper transcription latency depends on audio length and CPU speed."),
    ("Modal Verb", "A verb expressing necessity or possibility: will, shall, should, must, need. Our Reasoning Agent uses modal verbs to identify action item sentences."),
    ("Multipart Form Data", "An HTTP encoding format used to upload files. When Streamlit sends a file to FastAPI, it uses multipart/form-data encoding."),
    ("NER (Named Entity Recognition)", "The NLP task of identifying and classifying named entities in text. Powered by spaCy in this project."),
    ("NLP (Natural Language Processing)", "The field of AI concerned with enabling computers to understand and process human language. spaCy is our NLP engine."),
    ("Noun Chunk", "In linguistics, a noun phrase — a group of words centred on a noun ('the project deadline', 'our main vendor'). spaCy extracts these as topic candidates."),
    ("Pipeline", "A sequence of processing steps where output from one step becomes input to the next. Our 8-agent pipeline processes audio from raw bytes to structured summary."),
    ("Port", "A numbered channel on a computer used for network communication. FastAPI uses port 8000; Streamlit uses port 8501."),
    ("Primary Key", "A unique identifier for each row in a database table. Our meetings table uses an auto-incrementing integer as its primary key."),
    ("REST API", "REpresentational State Transfer — a standard style for web APIs using HTTP methods (GET, POST, PUT, DELETE). Our API is RESTful."),
    ("Session State", "In Streamlit, a persistent dictionary (st.session_state) that retains values across page re-renders within a single browser session."),
    ("SQLite", "A serverless, file-based relational database engine embedded in Python's standard library. Stores all meeting data in a single .db file."),
    ("Streamlit", "A Python library for building browser-based interfaces. The frontend of our system."),
    ("UUID (Universally Unique Identifier)", "A 128-bit random identifier. We generate one per pipeline run to uniquely identify each meeting session: e.g., 9fc2393b-cd70-4087-9f62-2683dd75df4f."),
    ("VAD (Voice Activity Detection)", "A technique that identifies which portions of an audio signal contain speech versus silence. Faster-Whisper's built-in VAD filter skips silence, producing cleaner segments."),
    ("Whisper", "An open-source speech recognition model released by OpenAI in 2022. Trained on 680,000 hours of multilingual audio. We use the 'base' variant via the Faster-Whisper library."),
]

for term, definition in terms:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.left_indent = Inches(0.2)
    bold_run = p.add_run(f"{term}: ")
    set_font(bold_run, size=11, bold=True, color=DARK_BLUE)
    def_run = p.add_run(definition)
    set_font(def_run, size=11, color=GREY)

doc.add_page_break()


# ═══════════════════════════════════════════════════════════════════════════════
#  PART 10 — PROJECT STRUCTURE SUMMARY
# ═══════════════════════════════════════════════════════════════════════════════
heading1("Part 10 — Complete Project Structure")

code_block([
    "meeting-intelligence/",
    "│",
    "├── agents/                    ← The 9 agent modules",
    "│   ├── input_agent.py         ← Validates & saves audio file",
    "│   ├── transcription_agent.py ← Faster-Whisper: audio → text + timestamps",
    "│   ├── perception_agent.py    ← spaCy: entities, topics, sentiment, speakers",
    "│   ├── memory_agent.py        ← SQLite write: persists session to database",
    "│   ├── context_agent.py       ← SQLite read: finds related past meetings",
    "│   ├── reasoning_agent.py     ← Rule-based: actions, risks, decisions",
    "│   ├── decision_agent.py      ← Logic: decides what outputs to generate",
    "│   ├── output_agent.py        ← Formats summary, writes files, updates DB",
    "│   └── mic_agent.py           ← Phase 2: live microphone capture",
    "│",
    "├── core/                      ← Shared infrastructure (no agents import from api/)",
    "│   ├── session.py             ← new_session() factory — the shared dict",
    "│   ├── database.py            ← All SQLite queries and schema creation",
    "│   └── pipeline.py            ← Chains all 8 agents in sequence",
    "│",
    "├── api/                       ← FastAPI backend (port 8000)",
    "│   ├── main.py                ← All HTTP routes for upload + history",
    "│   ├── live.py                ← Phase 2 routes: /live/start, /status, /stop",
    "│   └── models.py              ← Pydantic response type definitions",
    "│",
    "├── frontend/                  ← Streamlit UI (port 8501)",
    "│   └── app.py                 ← Complete browser interface",
    "│",
    "├── data/                      ← Auto-created. Never edit manually.",
    "│   ├── audio/                 ← Uploaded/recorded audio files",
    "│   ├── outputs/               ← Generated summaries and JSON exports",
    "│   └── meeting_intelligence.db ← SQLite database (6 tables)",
    "│",
    "├── models/                    ← Downloaded model weights",
    "│   └── whisper/               ← Faster-Whisper base model (~150MB)",
    "│",
    "├── tests/",
    "│   ├── test_agents.py         ← 14 unit tests for individual agents",
    "│   ├── test_pipeline.py       ← 4 integration tests for full pipeline",
    "│   └── sample_audio/          ← Test WAV files",
    "│",
    "├── .streamlit/config.toml     ← Disables usage stats prompt",
    "├── .env                       ← Configuration variables",
    "├── requirements.txt           ← All Python dependencies with versions",
    "├── run.bat                    ← Windows one-click launcher",
    "├── run.sh                     ← Unix/Mac launcher",
    "└── PROJECT.md                 ← Architecture blueprint document",
])

# Final note
divider()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("End of Document")
set_font(r, size=12, bold=True, color=DARK_BLUE)

p2 = doc.add_paragraph()
p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
r2 = p2.add_run("Meeting Intelligence System  ·  University Intelligent Agents Course  ·  2026")
set_font(r2, size=10, italic=True, color=GREY)


# ── Save ──────────────────────────────────────────────────────────────────────
output_path = "C:/Users/Aly ahmed/projects/ai-agents/meeting-intelligence/Meeting_Intelligence_Documentation.docx"
doc.save(output_path)
print(f"Document saved to: {output_path}")
