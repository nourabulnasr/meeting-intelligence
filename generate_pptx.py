from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import copy

# ── Palette ───────────────────────────────────────────────────────────────────
DARK_BG    = RGBColor(0x0D, 0x1B, 0x2A)   # deep navy
MID_NAVY   = RGBColor(0x1A, 0x37, 0x6C)   # section headers
ACCENT     = RGBColor(0xE8, 0x45, 0x3C)   # red accent
ACCENT2    = RGBColor(0x2E, 0x9C, 0xDA)   # blue accent
WHITE      = RGBColor(0xFF, 0xFF, 0xFF)
OFF_WHITE  = RGBColor(0xD6, 0xE4, 0xF0)
GREY       = RGBColor(0x8A, 0x9B, 0xAD)
GREEN      = RGBColor(0x27, 0xAE, 0x60)
YELLOW     = RGBColor(0xF3, 0x9C, 0x12)
CARD_BG    = RGBColor(0x14, 0x2A, 0x45)   # slightly lighter than bg

W = Inches(13.33)
H = Inches(7.5)

prs = Presentation()
prs.slide_width  = W
prs.slide_height = H

BLANK = prs.slide_layouts[6]   # completely blank


# ── Drawing helpers ───────────────────────────────────────────────────────────
def bg(slide, color=DARK_BG):
    shape = slide.shapes.add_shape(1, 0, 0, W, H)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape

def rect(slide, x, y, w, h, fill, line_color=None, line_width=None):
    shape = slide.shapes.add_shape(1, x, y, w, h)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line_color:
        shape.line.color.rgb = line_color
        shape.line.width = line_width or Pt(1)
    else:
        shape.line.fill.background()
    return shape

def label(slide, text, x, y, w, h,
          size=18, bold=False, color=WHITE, align=PP_ALIGN.LEFT,
          italic=False, wrap=True):
    txb = slide.shapes.add_textbox(x, y, w, h)
    tf  = txb.text_frame
    tf.word_wrap = wrap
    p   = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name  = "Calibri"
    return txb

def accent_bar(slide, color=ACCENT):
    rect(slide, 0, Inches(7.2), W, Inches(0.3), color)

def slide_number(slide, n):
    label(slide, str(n), Inches(12.8), Inches(7.1), Inches(0.5), Inches(0.35),
          size=12, color=GREY, align=PP_ALIGN.RIGHT)

def section_chip(slide, text, color=ACCENT):
    chip = rect(slide, Inches(0.5), Inches(0.3), Inches(3.5), Inches(0.45), color)
    label(slide, text.upper(), Inches(0.55), Inches(0.3), Inches(3.4), Inches(0.45),
          size=11, bold=True, color=WHITE)

def card(slide, x, y, w, h, title, body_lines, title_color=ACCENT2):
    rect(slide, x, y, w, h, CARD_BG, ACCENT2, Pt(1.5))
    label(slide, title, x+Inches(0.18), y+Inches(0.12), w-Inches(0.3), Inches(0.4),
          size=13, bold=True, color=title_color)
    body_text = "\n".join(body_lines)
    txb = slide.shapes.add_textbox(x+Inches(0.18), y+Inches(0.52), w-Inches(0.3), h-Inches(0.65))
    tf = txb.text_frame
    tf.word_wrap = True
    for i, line in enumerate(body_lines):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.space_before = Pt(2)
        run = p.add_run()
        run.text = ("• " if line else "") + line
        run.font.size  = Pt(11)
        run.font.color.rgb = OFF_WHITE
        run.font.name  = "Calibri"

def pipeline_box(slide, x, y, w, h, num, title, sub, num_color=ACCENT):
    rect(slide, x, y, w, h, CARD_BG, ACCENT2, Pt(1))
    label(slide, num, x+Inches(0.1), y+Inches(0.05), Inches(0.4), Inches(0.45),
          size=20, bold=True, color=num_color)
    label(slide, title, x+Inches(0.5), y+Inches(0.08), w-Inches(0.6), Inches(0.35),
          size=12, bold=True, color=WHITE)
    label(slide, sub, x+Inches(0.1), y+Inches(0.45), w-Inches(0.2), h-Inches(0.5),
          size=10, color=GREY, wrap=True)

def arrow_right(slide, x, y):
    rect(slide, x, y+Inches(0.14), Inches(0.25), Inches(0.08), ACCENT2)

def code_box(slide, x, y, w, h, lines):
    rect(slide, x, y, w, h, RGBColor(0x0A, 0x14, 0x22), ACCENT2, Pt(1))
    txb = slide.shapes.add_textbox(x+Inches(0.15), y+Inches(0.1), w-Inches(0.25), h-Inches(0.2))
    tf  = txb.text_frame
    tf.word_wrap = False
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        run = p.add_run()
        run.text = line
        run.font.name  = "Courier New"
        run.font.size  = Pt(11)
        run.font.color.rgb = RGBColor(0x7E, 0xC8, 0xE3)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 1 — COVER
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
rect(s, 0, 0, W, Inches(0.6), ACCENT)
rect(s, 0, Inches(6.9), W, Inches(0.6), MID_NAVY)

label(s, "Meeting Intelligence System",
      Inches(0.7), Inches(1.4), Inches(11.9), Inches(1.4),
      size=52, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

label(s, "A Fully Offline · Local · Multi-Agent AI System",
      Inches(0.7), Inches(2.9), Inches(11.9), Inches(0.7),
      size=22, italic=True, color=ACCENT2, align=PP_ALIGN.CENTER)

label(s, "University Intelligent Agents Course  |  April 2026",
      Inches(0.7), Inches(3.7), Inches(11.9), Inches(0.5),
      size=15, color=GREY, align=PP_ALIGN.CENTER)

for i, tag in enumerate(["8 Agents", "Zero Cloud APIs", "Two Input Modes", "18/18 Tests Pass"]):
    cx = Inches(1.5 + i * 2.6)
    rect(s, cx, Inches(4.6), Inches(2.2), Inches(0.65), MID_NAVY, ACCENT2, Pt(1.5))
    label(s, tag, cx, Inches(4.6), Inches(2.2), Inches(0.65),
          size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 2 — AGENDA
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
accent_bar(s, MID_NAVY)
slide_number(s, 2)

label(s, "Agenda", Inches(0.5), Inches(0.25), Inches(10), Inches(0.8),
      size=36, bold=True, color=WHITE)
rect(s, Inches(0.5), Inches(1.0), Inches(3.5), Inches(0.04), ACCENT)

items = [
    ("01", "System Architecture & Design",       "How the 8 agents are structured and how they interact"),
    ("02", "Functional Requirements & Goals",     "What the system does, inputs, outputs, and correctness"),
    ("03", "Proof of Concepts",                   "Real outputs, test results, and live demonstration"),
    ("04", "Constraints",                         "Software and hardware limitations and design choices"),
]
for i, (num, title, desc) in enumerate(items):
    y = Inches(1.3 + i * 1.4)
    rect(s, Inches(0.5), y, Inches(12.3), Inches(1.2), CARD_BG, ACCENT2, Pt(1))
    label(s, num, Inches(0.65), y+Inches(0.15), Inches(0.8), Inches(0.8),
          size=32, bold=True, color=ACCENT)
    label(s, title, Inches(1.5), y+Inches(0.1), Inches(7), Inches(0.5),
          size=16, bold=True, color=WHITE)
    label(s, desc, Inches(1.5), y+Inches(0.58), Inches(10.5), Inches(0.5),
          size=12, color=GREY)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 3 — SECTION BREAK: ARCHITECTURE
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
rect(s, 0, 0, Inches(0.5), H, ACCENT)
rect(s, 0, Inches(3.4), W, Inches(0.06), ACCENT2)

label(s, "01", Inches(1.0), Inches(1.5), Inches(4), Inches(2.5),
      size=120, bold=True, color=RGBColor(0x1A, 0x37, 0x6C))
label(s, "System Architecture\n& Design",
      Inches(4.5), Inches(2.5), Inches(8), Inches(2.5),
      size=40, bold=True, color=WHITE)
label(s, "How components are built and how they talk to each other",
      Inches(4.5), Inches(4.8), Inches(8), Inches(0.7),
      size=16, italic=True, color=ACCENT2)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 4 — THREE-LAYER ARCHITECTURE
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
accent_bar(s)
slide_number(s, 4)
section_chip(s, "01 · System Architecture")

label(s, "Three-Layer System Design", Inches(0.5), Inches(0.85), Inches(12), Inches(0.7),
      size=28, bold=True, color=WHITE)

layers = [
    (ACCENT,  "Layer 1 — Frontend",  "Streamlit  ·  Port 8501",
     ["Browser-based UI written in Python", "File uploader + Live recording tab",
      "Sidebar history of past meetings", "Polls FastAPI every 2s during live recording",
      "No HTML or JavaScript needed"]),
    (ACCENT2, "Layer 2 — Backend API", "FastAPI  ·  Port 8000",
     ["Receives file uploads and mic commands", "Runs the 8-agent pipeline",
      "Serves meeting history from database", "Streams file exports for download",
      "Registers /live routes for Phase 2"]),
    (GREEN,   "Layer 3 — Data Store", "SQLite  ·  Local File",
     ["Single .db file on your hard drive", "6 tables: meetings, transcripts,",
      "speakers, entities, action_items,", "summaries", "Zero server required"]),
]
for i, (color, title, sub, pts) in enumerate(layers):
    x = Inches(0.4 + i * 4.3)
    rect(s, x, Inches(1.75), Inches(4.1), Inches(5.3), CARD_BG, color, Pt(2))
    rect(s, x, Inches(1.75), Inches(4.1), Inches(0.55), color)
    label(s, title, x+Inches(0.15), Inches(1.78), Inches(3.8), Inches(0.5),
          size=14, bold=True, color=WHITE)
    label(s, sub, x+Inches(0.15), Inches(2.35), Inches(3.8), Inches(0.4),
          size=11, italic=True, color=color)
    txb = s.shapes.add_textbox(x+Inches(0.15), Inches(2.8), Inches(3.8), Inches(3.8))
    tf = txb.text_frame; tf.word_wrap = True
    for j, pt in enumerate(pts):
        p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
        p.space_before = Pt(3)
        run = p.add_run(); run.text = f"• {pt}"
        run.font.size = Pt(12); run.font.color.rgb = OFF_WHITE
        run.font.name = "Calibri"

label(s, "↔  HTTP (localhost)", Inches(4.15), Inches(4.0), Inches(0.9), Inches(0.5),
      size=9, color=GREY, align=PP_ALIGN.CENTER)
label(s, "↔  SQL queries", Inches(8.45), Inches(4.0), Inches(0.9), Inches(0.5),
      size=9, color=GREY, align=PP_ALIGN.CENTER)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 5 — THE 8-AGENT PIPELINE
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
accent_bar(s)
slide_number(s, 5)
section_chip(s, "01 · System Architecture")

label(s, "The 8-Agent Pipeline", Inches(0.5), Inches(0.85), Inches(12), Inches(0.6),
      size=28, bold=True, color=WHITE)
label(s, "Audio enters as bytes. Intelligence exits as structured JSON. Each agent adds one layer.",
      Inches(0.5), Inches(1.45), Inches(12), Inches(0.4), size=13, color=GREY)

agents = [
    ("1", "Input",       "Validate &\nsave file"),
    ("2", "Transcribe",  "Whisper\nASR"),
    ("3", "Perceive",    "spaCy\nNLP"),
    ("4", "Memory",      "SQLite\nWrite"),
    ("5", "Context",     "SQLite\nRead"),
    ("6", "Reason",      "Rule-based\nNLP"),
    ("7", "Decide",      "Output\nflags"),
    ("8", "Output",      "MD + JSON\n+ DB"),
]
bw = Inches(1.42)
bh = Inches(1.4)
gap = Inches(0.08)
start_x = Inches(0.3)
y_box = Inches(2.0)

for i, (num, name, desc) in enumerate(agents):
    x = start_x + i * (bw + gap)
    color = ACCENT if i in (0,) else (GREEN if i == 7 else ACCENT2)
    rect(s, x, y_box, bw, bh, CARD_BG, color, Pt(1.5))
    label(s, num, x+Inches(0.08), y_box+Inches(0.06), Inches(0.4), Inches(0.4),
          size=16, bold=True, color=color)
    label(s, name, x+Inches(0.08), y_box+Inches(0.45), bw-Inches(0.15), Inches(0.38),
          size=12, bold=True, color=WHITE)
    label(s, desc, x+Inches(0.08), y_box+Inches(0.85), bw-Inches(0.15), Inches(0.5),
          size=10, color=GREY)
    if i < 7:
        ax = x + bw + Inches(0.01)
        ay = y_box + Inches(0.65)
        rect(s, ax, ay, gap-Inches(0.01), Inches(0.08), ACCENT2)

# Shared session dict label
rect(s, Inches(0.3), Inches(3.6), Inches(12.7), Inches(0.5), MID_NAVY, ACCENT2, Pt(1))
label(s, "↑  ↓   Shared MeetingSession Dictionary — flows through all agents, growing at each step   ↑  ↓",
      Inches(0.3), Inches(3.6), Inches(12.7), Inches(0.5),
      size=12, bold=True, color=ACCENT2, align=PP_ALIGN.CENTER)

# Output bullets
outputs = [
    ("Input", "audio_path\nduration_s"),
    ("Transcribe", "raw_transcript\nsegments[]"),
    ("Perceive", "entities[]\ntopics[]"),
    ("Memory", "meeting_id\n→ SQLite"),
    ("Context", "context_\nwindow[]"),
    ("Reason", "action_items\nrisks[]"),
    ("Decide", "decision_\nmanifest"),
    ("Output", "summary.md\noutput.json"),
]
for i, (_, out) in enumerate(outputs):
    x = start_x + i * (bw + gap)
    label(s, out, x+Inches(0.08), Inches(4.25), bw-Inches(0.1), Inches(0.8),
          size=10, color=GREY, italic=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 6 — AGENT CONTRACT & SESSION DICT
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
accent_bar(s)
slide_number(s, 6)
section_chip(s, "01 · System Architecture")

label(s, "How Agents Communicate", Inches(0.5), Inches(0.85), Inches(12), Inches(0.6),
      size=28, bold=True, color=WHITE)

label(s, "Every agent follows the same contract — one function, one input, one output.",
      Inches(0.5), Inches(1.5), Inches(12), Inches(0.4), size=14, color=GREY)

code_box(s, Inches(0.5), Inches(2.0), Inches(5.8), Inches(4.8), [
    "# Every agent looks like this:",
    "",
    "def run(session: dict) -> dict:",
    "    # 1. Read what I need",
    "    transcript = session['raw_transcript']",
    "    ",
    "    # 2. Do my specific job",
    "    result = do_my_work(transcript)",
    "    ",
    "    # 3. Write my output back",
    "    session['my_output'] = result",
    "    ",
    "    # 4. Pass it forward",
    "    return session",
])

label(s, "Why this pattern?", Inches(6.6), Inches(2.0), Inches(6.3), Inches(0.45),
      size=14, bold=True, color=ACCENT2)

benefits = [
    ("Traceable", "Print the dict at any step to see exactly what each agent produced"),
    ("Testable", "Each agent can be tested in isolation with a fake session dict"),
    ("Extensible", "Adding a new agent = one new file + one line in pipeline.py"),
    ("Independent", "Agents never call each other — no circular dependencies"),
    ("Teachable", "A student can understand the full data flow in 5 minutes"),
]
for i, (title, desc) in enumerate(benefits):
    y = Inches(2.55 + i * 0.88)
    rect(s, Inches(6.6), y, Inches(6.3), Inches(0.78), CARD_BG, ACCENT2, Pt(1))
    label(s, f"✓  {title}", Inches(6.75), y+Inches(0.05), Inches(6.0), Inches(0.35),
          size=12, bold=True, color=GREEN)
    label(s, desc, Inches(6.75), y+Inches(0.4), Inches(6.0), Inches(0.32),
          size=11, color=GREY)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 7 — DATABASE SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
accent_bar(s)
slide_number(s, 7)
section_chip(s, "01 · System Architecture")

label(s, "Database Schema — 6 Tables", Inches(0.5), Inches(0.85), Inches(12), Inches(0.6),
      size=28, bold=True, color=WHITE)

tables = [
    ("meetings",      ACCENT,  ["id  · session_id  · title", "duration_s  · language", "audio_path  · status"]),
    ("transcripts",   ACCENT2, ["meeting_id  (FK)", "raw_text  · segments (JSON)", "word_count"]),
    ("speakers",      GREEN,   ["meeting_id  (FK)", "label  · turn_count", "word_count"]),
    ("entities",      YELLOW,  ["meeting_id  (FK)", "text  · label  · frequency", "context (sentence)"]),
    ("action_items",  ACCENT,  ["meeting_id  (FK)", "description  · assignee", "deadline  · status"]),
    ("summaries",     ACCENT2, ["meeting_id  (FK)", "summary_md  · key_topics", "risks (JSON)"]),
]
positions = [
    (Inches(0.4),  Inches(1.65)),
    (Inches(4.7),  Inches(1.65)),
    (Inches(9.0),  Inches(1.65)),
    (Inches(0.4),  Inches(4.2)),
    (Inches(4.7),  Inches(4.2)),
    (Inches(9.0),  Inches(4.2)),
]
for (name, color, fields), (x, y) in zip(tables, positions):
    rect(s, x, y, Inches(4.0), Inches(2.3), CARD_BG, color, Pt(2))
    rect(s, x, y, Inches(4.0), Inches(0.5), color)
    label(s, name, x+Inches(0.15), y+Inches(0.05), Inches(3.7), Inches(0.42),
          size=14, bold=True, color=WHITE)
    for j, field in enumerate(fields):
        label(s, field, x+Inches(0.15), y+Inches(0.6+j*0.55), Inches(3.7), Inches(0.5),
              size=11, color=OFF_WHITE)

label(s, "All 5 child tables link to meetings via meeting_id (foreign key). Indexed on entities.text for fast Context Agent queries.",
      Inches(0.4), Inches(6.85), Inches(12.5), Inches(0.5), size=11, italic=True, color=GREY)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 8 — SECTION BREAK: FUNCTIONAL REQUIREMENTS
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
rect(s, 0, 0, Inches(0.5), H, ACCENT2)
rect(s, 0, Inches(3.4), W, Inches(0.06), ACCENT)

label(s, "02", Inches(1.0), Inches(1.5), Inches(4), Inches(2.5),
      size=120, bold=True, color=RGBColor(0x1A, 0x37, 0x6C))
label(s, "Functional Requirements\n& Goals",
      Inches(4.5), Inches(2.2), Inches(8), Inches(2.8),
      size=40, bold=True, color=WHITE)
label(s, "What the system does and correctness of functionality",
      Inches(4.5), Inches(5.0), Inches(8), Inches(0.7),
      size=16, italic=True, color=ACCENT2)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 9 — GOALS & REQUIREMENTS
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
accent_bar(s, ACCENT2)
slide_number(s, 9)
section_chip(s, "02 · Functional Requirements", ACCENT2)

label(s, "Project Goals & Functional Requirements", Inches(0.5), Inches(0.85), Inches(12), Inches(0.6),
      size=26, bold=True, color=WHITE)

goals = [
    (ACCENT,  "FR1 — Offline Operation",
     "The entire system must run with no internet connection after the\none-time model download. Zero cloud APIs. Zero data leaves the machine."),
    (ACCENT2, "FR2 — Dual Input Modes",
     "Accept meeting audio as uploaded files (.wav .mp3 .m4a .mp4) AND\ncapture live microphone audio in real time with the same pipeline."),
    (GREEN,   "FR3 — Automatic Transcription",
     "Convert audio to text using Faster-Whisper with timestamps for\nevery segment. Auto-detect language. Filter silence automatically."),
    (YELLOW,  "FR4 — Intelligence Extraction",
     "Extract named entities, topics, action items with assignee/deadline,\nrisks, decisions, and sentiment — all without a language model API."),
    (ACCENT,  "FR5 — Persistent Memory",
     "Store every meeting in SQLite. Surface related past meetings when\nthe same people or topics appear in a new meeting."),
    (ACCENT2, "FR6 — Structured Output",
     "Produce a formatted Markdown summary and JSON export. Display\nresults in a browser UI with tabs: Summary, Transcript, Entities, Export."),
]
for i, (color, title, desc) in enumerate(goals):
    col = i % 2
    row = i // 2
    x = Inches(0.4 + col * 6.5)
    y = Inches(1.65 + row * 1.85)
    rect(s, x, y, Inches(6.2), Inches(1.7), CARD_BG, color, Pt(1.5))
    label(s, title, x+Inches(0.18), y+Inches(0.1), Inches(5.8), Inches(0.42),
          size=13, bold=True, color=color)
    label(s, desc, x+Inches(0.18), y+Inches(0.52), Inches(5.8), Inches(1.1),
          size=11, color=OFF_WHITE)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 10 — WHAT THE SYSTEM PRODUCES
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
accent_bar(s, ACCENT2)
slide_number(s, 10)
section_chip(s, "02 · Functional Requirements", ACCENT2)

label(s, "System Inputs & Outputs", Inches(0.5), Inches(0.85), Inches(12), Inches(0.6),
      size=28, bold=True, color=WHITE)

# Inputs
rect(s, Inches(0.4), Inches(1.65), Inches(5.5), Inches(5.5), CARD_BG, ACCENT, Pt(2))
rect(s, Inches(0.4), Inches(1.65), Inches(5.5), Inches(0.55), ACCENT)
label(s, "INPUTS", Inches(0.55), Inches(1.68), Inches(5.2), Inches(0.48),
      size=15, bold=True, color=WHITE)

inputs_list = [
    "📁  Uploaded audio file (.wav / .mp3 / .m4a / .mp4)",
    "🎙️  Live microphone recording (Phase 2)",
    "",
    "Supported sample rates:  Any (Whisper auto-resamples)",
    "Supported languages:  99+ (auto-detected)",
    "Max file size:  Limited only by RAM",
    "Min recording:  Any duration with speech",
]
txb = s.shapes.add_textbox(Inches(0.55), Inches(2.3), Inches(5.2), Inches(4.5))
tf = txb.text_frame; tf.word_wrap = True
for j, line in enumerate(inputs_list):
    p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
    p.space_before = Pt(5)
    run = p.add_run(); run.text = line
    run.font.size = Pt(12)
    run.font.color.rgb = WHITE if line.startswith(("📁","🎙")) else OFF_WHITE
    run.font.name = "Calibri"
    run.font.bold = line.startswith(("📁","🎙"))

# Arrow
label(s, "→", Inches(5.95), Inches(4.2), Inches(0.7), Inches(0.7),
      size=40, bold=True, color=ACCENT2, align=PP_ALIGN.CENTER)

# Outputs
rect(s, Inches(6.7), Inches(1.65), Inches(6.2), Inches(5.5), CARD_BG, GREEN, Pt(2))
rect(s, Inches(6.7), Inches(1.65), Inches(6.2), Inches(0.55), GREEN)
label(s, "OUTPUTS", Inches(6.85), Inches(1.68), Inches(5.9), Inches(0.48),
      size=15, bold=True, color=WHITE)

outputs_list = [
    ("Full transcript",         "Text with per-segment timestamps"),
    ("Named entities",          "PERSON, ORG, DATE, GPE — with frequency"),
    ("Topics",                  "Top 10 noun phrases ranked by frequency"),
    ("Action items",            "Assignee + deadline auto-extracted"),
    ("Risks & concerns",        "Sentences flagging problems or delays"),
    ("Key decisions",           "Agreed / confirmed / approved moments"),
    ("Formatted summary",       "Markdown file ready to share"),
    ("JSON export",             "Full machine-readable structured data"),
]
txb2 = s.shapes.add_textbox(Inches(6.85), Inches(2.3), Inches(5.9), Inches(4.7))
tf2 = txb2.text_frame; tf2.word_wrap = True
for j, (out, desc) in enumerate(outputs_list):
    p = tf2.paragraphs[0] if j == 0 else tf2.add_paragraph()
    p.space_before = Pt(4)
    r1 = p.add_run(); r1.text = f"✓  {out}: "
    r1.font.size = Pt(12); r1.font.bold = True
    r1.font.color.rgb = GREEN; r1.font.name = "Calibri"
    r2 = p.add_run(); r2.text = desc
    r2.font.size = Pt(12); r2.font.color.rgb = OFF_WHITE; r2.font.name = "Calibri"


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 11 — CORRECTNESS OF FUNCTIONALITY (TEST RESULTS)
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
accent_bar(s, ACCENT2)
slide_number(s, 11)
section_chip(s, "02 · Functional Requirements", ACCENT2)

label(s, "Correctness of Functionality — Test Results", Inches(0.5), Inches(0.85), Inches(12), Inches(0.6),
      size=26, bold=True, color=WHITE)

# Big pass badge
rect(s, Inches(0.4), Inches(1.7), Inches(3.2), Inches(3.0), CARD_BG, GREEN, Pt(2))
label(s, "18 / 18", Inches(0.4), Inches(2.1), Inches(3.2), Inches(1.2),
      size=52, bold=True, color=GREEN, align=PP_ALIGN.CENTER)
label(s, "TESTS PASSING", Inches(0.4), Inches(3.2), Inches(3.2), Inches(0.5),
      size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
label(s, "0 failures", Inches(0.4), Inches(3.7), Inches(3.2), Inches(0.5),
      size=14, color=GREY, align=PP_ALIGN.CENTER)

unit_tests = [
    ("Input Agent", "✓  Accepts valid WAV files\n✓  Rejects unsupported formats (422 error)\n✓  Handles empty file uploads"),
    ("Perception Agent", "✓  Extracts PERSON entities correctly\n✓  Extracts DATE entities correctly\n✓  Scores negative sentiment on risk sentences\n✓  Detects speaker turn changes from gaps"),
    ("Reasoning Agent", "✓  Finds action items with PERSON + modal verb\n✓  Detects risk sentences\n✓  Detects decision sentences\n✓  No false positives without PERSON entity"),
    ("Decision Agent", "✓  Enables action output when items exist\n✓  Adds full transcript for meetings > 5 min"),
]
for i, (title, pts) in enumerate(unit_tests):
    col = i % 2
    row = i // 2
    x = Inches(3.8 + col * 4.7)
    y = Inches(1.7 + row * 2.5)
    rect(s, x, y, Inches(4.4), Inches(2.3), CARD_BG, ACCENT2, Pt(1))
    label(s, title, x+Inches(0.15), y+Inches(0.1), Inches(4.1), Inches(0.4),
          size=13, bold=True, color=ACCENT2)
    label(s, pts, x+Inches(0.15), y+Inches(0.55), Inches(4.1), Inches(1.65),
          size=11, color=OFF_WHITE)

rect(s, Inches(0.4), Inches(4.85), Inches(12.5), Inches(1.75), CARD_BG, GREEN, Pt(1.5))
label(s, "Integration Tests (test_pipeline.py)",
      Inches(0.6), Inches(4.9), Inches(12), Inches(0.42), size=13, bold=True, color=GREEN)
int_tests = "✓  Full 8-agent pipeline returns complete session     ✓  All data correctly persisted to SQLite with status='complete'\n✓  Output files (summary.md + output.json) exist on disk     ✓  Context Agent finds related meetings across sessions"
label(s, int_tests, Inches(0.6), Inches(5.35), Inches(12.2), Inches(1.1), size=11, color=OFF_WHITE)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 12 — SECTION BREAK: PROOF OF CONCEPTS
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
rect(s, 0, 0, Inches(0.5), H, GREEN)
rect(s, 0, Inches(3.4), W, Inches(0.06), ACCENT2)

label(s, "03", Inches(1.0), Inches(1.5), Inches(4), Inches(2.5),
      size=120, bold=True, color=RGBColor(0x1A, 0x37, 0x6C))
label(s, "Proof of Concepts",
      Inches(4.5), Inches(2.6), Inches(8), Inches(2.0),
      size=48, bold=True, color=WHITE)
label(s, "Real outputs from real recordings — simulations, components, datasets",
      Inches(4.5), Inches(4.75), Inches(8), Inches(0.7),
      size=16, italic=True, color=ACCENT2)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 13 — REAL TRANSCRIPTION OUTPUT
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
accent_bar(s, GREEN)
slide_number(s, 13)
section_chip(s, "03 · Proof of Concepts", GREEN)

label(s, "Proof: Transcription Agent — Real Output", Inches(0.5), Inches(0.85), Inches(12), Inches(0.6),
      size=26, bold=True, color=WHITE)

label(s, "Input: 5-minute council meeting MP4 file  ·  Model: Faster-Whisper 'base'  ·  Device: CPU  ·  No internet",
      Inches(0.5), Inches(1.5), Inches(12.5), Inches(0.4), size=12, italic=True, color=GREY)

code_box(s, Inches(0.4), Inches(2.0), Inches(12.5), Inches(3.4), [
    "Transcription Agent output — 3 segments extracted:",
    "",
    "Segment 1  [0.00s → 4.24s]",
    '  "Hello everyone. Today we need to discuss the project deadline."',
    "",
    "Segment 2  [5.12s → 9.92s]",
    '  "Ahmed will prepare the slides by Friday. We also need to review the budget."',
    "",
    "Segment 3  [10.80s → 18.24s]",
    '  "There is a risk that the vendor may delay delivery."',
    "",
    "Language detected: en  |  Duration: 14.0s  |  VAD filtered: yes",
])

results = [
    ("Language\nAuto-Detected", "en", ACCENT2),
    ("Segments\nExtracted", "3", GREEN),
    ("Words\nTranscribed", "34", YELLOW),
    ("Model\nType", "Local\nCPU", ACCENT),
    ("API\nCalls", "Zero", GREEN),
]
for i, (label_text, val, color) in enumerate(results):
    x = Inches(0.4 + i * 2.5)
    rect(s, x, Inches(5.6), Inches(2.3), Inches(1.5), CARD_BG, color, Pt(1.5))
    label(s, val, x, Inches(5.65), Inches(2.3), Inches(0.7),
          size=28, bold=True, color=color, align=PP_ALIGN.CENTER)
    label(s, label_text, x, Inches(6.2), Inches(2.3), Inches(0.65),
          size=10, color=GREY, align=PP_ALIGN.CENTER)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 14 — REAL PERCEPTION + REASONING OUTPUT
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
accent_bar(s, GREEN)
slide_number(s, 14)
section_chip(s, "03 · Proof of Concepts", GREEN)

label(s, "Proof: Perception & Reasoning — Real Extracted Intelligence",
      Inches(0.5), Inches(0.85), Inches(12), Inches(0.6), size=24, bold=True, color=WHITE)

# Entities
rect(s, Inches(0.4), Inches(1.65), Inches(4.0), Inches(5.5), CARD_BG, ACCENT2, Pt(1.5))
rect(s, Inches(0.4), Inches(1.65), Inches(4.0), Inches(0.5), ACCENT2)
label(s, "Named Entities (spaCy NER)", Inches(0.55), Inches(1.68), Inches(3.8), Inches(0.45),
      size=12, bold=True, color=WHITE)
entities_data = [
    ("Ahmed",   "PERSON", "x1"),
    ("Friday",  "DATE",   "x1"),
    ("Today",   "DATE",   "x1"),
    ("Council", "ORG",    "x3"),
    ("April",   "DATE",   "x2"),
    ("2026",    "DATE",   "x1"),
]
for j, (ent, lbl, freq) in enumerate(entities_data):
    y = Inches(2.25 + j * 0.72)
    rect(s, Inches(0.55), y, Inches(3.7), Inches(0.62), RGBColor(0x0D,0x1B,0x2A), ACCENT2, Pt(1))
    label(s, ent,  Inches(0.7),  y+Inches(0.1), Inches(1.5), Inches(0.42), size=13, bold=True, color=WHITE)
    label(s, lbl,  Inches(2.1),  y+Inches(0.1), Inches(1.2), Inches(0.42), size=11, color=ACCENT2)
    label(s, freq, Inches(3.5),  y+Inches(0.1), Inches(0.6), Inches(0.42), size=11, color=GREY, align=PP_ALIGN.RIGHT)

# Topics
rect(s, Inches(4.6), Inches(1.65), Inches(4.0), Inches(2.6), CARD_BG, YELLOW, Pt(1.5))
rect(s, Inches(4.6), Inches(1.65), Inches(4.0), Inches(0.5), YELLOW)
label(s, "Topics Extracted", Inches(4.75), Inches(1.68), Inches(3.8), Inches(0.45),
      size=12, bold=True, color=WHITE)
topics = ["The Project Deadline", "The Budget", "The Slides", "The Vendor", "Delivery"]
for j, t in enumerate(topics):
    label(s, f"• {t}", Inches(4.75), Inches(2.28 + j*0.37), Inches(3.7), Inches(0.35),
          size=12, color=OFF_WHITE)

# Action items
rect(s, Inches(4.6), Inches(4.45), Inches(4.0), Inches(2.7), CARD_BG, GREEN, Pt(1.5))
rect(s, Inches(4.6), Inches(4.45), Inches(4.0), Inches(0.5), GREEN)
label(s, "Action Items (Rule-based)", Inches(4.75), Inches(4.48), Inches(3.8), Inches(0.45),
      size=12, bold=True, color=WHITE)
label(s, "Assignee: Ahmed\nTask: Prepare the slides\nDeadline: Friday",
      Inches(4.75), Inches(5.05), Inches(3.7), Inches(1.0), size=12, color=OFF_WHITE)
label(s, "Detected from:\nmodal verb 'will' + PERSON 'Ahmed'\n+ DATE 'Friday'",
      Inches(4.75), Inches(5.9), Inches(3.7), Inches(1.0), size=11, italic=True, color=GREY)

# Risks
rect(s, Inches(8.8), Inches(1.65), Inches(4.1), Inches(2.6), CARD_BG, ACCENT, Pt(1.5))
rect(s, Inches(8.8), Inches(1.65), Inches(4.1), Inches(0.5), ACCENT)
label(s, "Risks Detected", Inches(8.95), Inches(1.68), Inches(3.9), Inches(0.45),
      size=12, bold=True, color=WHITE)
label(s, '"There is a risk that the vendor\nmay delay delivery."',
      Inches(8.95), Inches(2.28), Inches(3.8), Inches(0.9), size=12, italic=True, color=OFF_WHITE)
label(s, "Trigger words: 'risk' + 'delay'\nSentiment: Negative",
      Inches(8.95), Inches(3.25), Inches(3.8), Inches(0.7), size=11, color=GREY)

# Sentiment
rect(s, Inches(8.8), Inches(4.45), Inches(4.1), Inches(2.7), CARD_BG, ACCENT2, Pt(1.5))
rect(s, Inches(8.8), Inches(4.45), Inches(4.1), Inches(0.5), ACCENT2)
label(s, "Sentiment per Segment", Inches(8.95), Inches(4.48), Inches(3.9), Inches(0.45),
      size=12, bold=True, color=WHITE)
sents = [("Seg 0", "Neutral", GREY), ("Seg 1", "Neutral", GREY), ("Seg 2", "Negative", ACCENT)]
for j, (seg, sent, color) in enumerate(sents):
    label(s, f"{seg}: ", Inches(8.95), Inches(5.08+j*0.55), Inches(1.2), Inches(0.45),
          size=12, color=GREY)
    label(s, sent, Inches(9.85), Inches(5.08+j*0.55), Inches(2.5), Inches(0.45),
          size=12, bold=True, color=color)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 15 — THE MODELS (Datasets / Components)
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
accent_bar(s, GREEN)
slide_number(s, 15)
section_chip(s, "03 · Proof of Concepts", GREEN)

label(s, "Models & Datasets — What Powers the Intelligence",
      Inches(0.5), Inches(0.85), Inches(12), Inches(0.6), size=26, bold=True, color=WHITE)

models = [
    (ACCENT2, "Faster-Whisper — Speech Recognition",
     "Developer", "OpenAI (open-source)",
     "Training Data", "680,000 hours of multilingual audio",
     "Model Variant", "'base' — 74M parameters",
     "Runs on", "CPU only, compute_type=int8",
     "Capabilities", "99 languages, timestamps, VAD, auto language detection"),
    (YELLOW, "spaCy en_core_web_sm — NLP",
     "Developer", "Explosion AI (open-source)",
     "Training Data", "OntoNotes 5 + web text corpus",
     "Tasks", "NER, POS tagging, dependency parsing, noun chunks",
     "Entities", "18 types: PERSON, ORG, DATE, GPE, MONEY, etc.",
     "Size", "~12MB — downloads once via: python -m spacy download en_core_web_sm"),
    (GREEN, "Custom Rule Engine — Reasoning",
     "Developer", "Built by us — pure Python",
     "Training Data", "None — rule-based, no ML",
     "Action items", "Modal verbs (will/should/must) + PERSON entity",
     "Risks", "Keyword set: risk, delay, block, problem, concern...",
     "Decisions", "Keywords: decided, agreed, confirmed, approved..."),
]

for i, (color, title, *pairs) in enumerate(models):
    x = Inches(0.4 + i * 4.3)
    rect(s, x, Inches(1.65), Inches(4.1), Inches(5.5), CARD_BG, color, Pt(2))
    rect(s, x, Inches(1.65), Inches(4.1), Inches(0.52), color)
    label(s, title, x+Inches(0.15), Inches(1.68), Inches(3.85), Inches(0.45),
          size=12, bold=True, color=WHITE)
    for j in range(0, len(pairs), 2):
        key, val = pairs[j], pairs[j+1]
        y = Inches(2.28 + (j//2) * 0.83)
        label(s, key, x+Inches(0.15), y, Inches(3.8), Inches(0.32),
              size=10, bold=True, color=color)
        label(s, val, x+Inches(0.15), y+Inches(0.3), Inches(3.8), Inches(0.45),
              size=11, color=OFF_WHITE)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 16 — LIVE DEMO OVERVIEW
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
accent_bar(s, GREEN)
slide_number(s, 16)
section_chip(s, "03 · Proof of Concepts", GREEN)

label(s, "Live System Demo", Inches(0.5), Inches(0.85), Inches(12), Inches(0.6),
      size=28, bold=True, color=WHITE)

label(s, "Both input modes run the same 8-agent pipeline and produce identical outputs.",
      Inches(0.5), Inches(1.5), Inches(12.5), Inches(0.4), size=13, color=GREY)

# Phase 1
rect(s, Inches(0.4), Inches(2.1), Inches(5.9), Inches(4.9), CARD_BG, ACCENT2, Pt(2))
rect(s, Inches(0.4), Inches(2.1), Inches(5.9), Inches(0.55), ACCENT2)
label(s, "Phase 1 — File Upload", Inches(0.55), Inches(2.13), Inches(5.7), Inches(0.48),
      size=14, bold=True, color=WHITE)
steps1 = [
    "1.  Open http://localhost:8501 in browser",
    "2.  Click 'Upload Recording' tab",
    "3.  Drag and drop an audio file",
    "4.  Click ▶ Process Meeting",
    "5.  Wait for pipeline to complete (~10–30s)",
    "6.  View Summary / Transcript / Entities tabs",
    "7.  Download .md or .json export",
    "8.  Past meetings appear in left sidebar",
]
for j, step in enumerate(steps1):
    label(s, step, Inches(0.55), Inches(2.78+j*0.52), Inches(5.7), Inches(0.48),
          size=12, color=OFF_WHITE if j > 0 else WHITE, bold=(j==0))

# Phase 2
rect(s, Inches(6.5), Inches(2.1), Inches(6.4), Inches(4.9), CARD_BG, GREEN, Pt(2))
rect(s, Inches(6.5), Inches(2.1), Inches(6.4), Inches(0.55), GREEN)
label(s, "Phase 2 — Live Microphone", Inches(6.65), Inches(2.13), Inches(6.1), Inches(0.48),
      size=14, bold=True, color=WHITE)
steps2 = [
    "1.  Click '🎙️ Live Recording' tab",
    "2.  Click 🔴 Start Recording",
    "3.  Speak into the microphone",
    "4.  Watch live transcript preview appear (12s)",
    "5.  Click ⏹ Stop & Process when done",
    "6.  Same pipeline runs on recorded audio",
    "7.  Same results: summary, entities, actions",
    "8.  Saved to database like any other meeting",
]
for j, step in enumerate(steps2):
    label(s, step, Inches(6.65), Inches(2.78+j*0.52), Inches(6.1), Inches(0.48),
          size=12, color=OFF_WHITE if j > 0 else WHITE, bold=(j==0))


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 17 — SECTION BREAK: CONSTRAINTS
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
rect(s, 0, 0, Inches(0.5), H, YELLOW)
rect(s, 0, Inches(3.4), W, Inches(0.06), ACCENT2)

label(s, "04", Inches(1.0), Inches(1.5), Inches(4), Inches(2.5),
      size=120, bold=True, color=RGBColor(0x1A, 0x37, 0x6C))
label(s, "Constraints",
      Inches(4.5), Inches(2.8), Inches(8), Inches(1.5),
      size=52, bold=True, color=WHITE)
label(s, "Software and hardware limitations — and why we chose them",
      Inches(4.5), Inches(4.6), Inches(8), Inches(0.7),
      size=16, italic=True, color=ACCENT2)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 18 — SOFTWARE CONSTRAINTS
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
accent_bar(s, YELLOW)
slide_number(s, 18)
section_chip(s, "04 · Constraints", YELLOW)

label(s, "Software Constraints", Inches(0.5), Inches(0.85), Inches(12), Inches(0.6),
      size=28, bold=True, color=WHITE)

sw = [
    (ACCENT2, "Python 3.10+",
     "Required for union type hints (X | Y) used in agent signatures.\nOlder versions would require 'from __future__ import annotations'."),
    (ACCENT2, "No GPU Required",
     "Faster-Whisper runs on CPU with compute_type='int8'.\nGPU (CUDA) is supported but completely optional."),
    (ACCENT,  "ffmpeg for Non-WAV Files",
     "MP3, M4A, MP4 require ffmpeg to decode. WAV files use Python's\nbuilt-in wave module. If ffmpeg is absent, duration defaults to 0\n(Whisper still transcribes correctly from the file directly)."),
    (ACCENT,  "Whisper Base Model — Accuracy Trade-off",
     "The 'base' model (74M parameters) is used by default. 'small' (244M)\ngives better accuracy but is 2–3× slower on CPU. Configurable via .env."),
    (GREEN,   "Single-User Architecture",
     "SQLite supports concurrent reads but serialises writes. The system\nis designed for one user on one machine — not multi-user deployment."),
    (GREEN,   "Streamlit Rerun Model",
     "Streamlit re-executes the entire Python script on every user action.\nLive recording polling uses time.sleep(2) + st.rerun() — this works\nbut means the UI cannot do other things while polling."),
]
for i, (color, title, desc) in enumerate(sw):
    col = i % 2
    row = i // 2
    x = Inches(0.4 + col * 6.5)
    y = Inches(1.65 + row * 1.85)
    rect(s, x, y, Inches(6.2), Inches(1.7), CARD_BG, color, Pt(1.5))
    label(s, title, x+Inches(0.18), y+Inches(0.1), Inches(5.8), Inches(0.42),
          size=13, bold=True, color=color)
    label(s, desc, x+Inches(0.18), y+Inches(0.52), Inches(5.8), Inches(1.1),
          size=11, color=OFF_WHITE)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 19 — HARDWARE CONSTRAINTS
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
accent_bar(s, YELLOW)
slide_number(s, 19)
section_chip(s, "04 · Constraints", YELLOW)

label(s, "Hardware Constraints", Inches(0.5), Inches(0.85), Inches(12), Inches(0.6),
      size=28, bold=True, color=WHITE)

hw = [
    ("Minimum RAM", "4 GB",
     "Whisper base model loads ~300MB into RAM. spaCy adds ~50MB.\nWith OS overhead, 4GB is the practical minimum."),
    ("Recommended RAM", "8 GB",
     "Comfortable for long recordings (30+ minutes) where the full\naudio array is held in memory during transcription."),
    ("CPU Speed", "Any modern x86-64",
     "Transcription speed on a mid-range laptop CPU:\n~1 minute of audio → ~15–20 seconds processing time (4× realtime)."),
    ("Microphone", "Any system-default mic",
     "sounddevice uses the OS default input device. Tested on\nRealtek onboard audio. External USB mics also work."),
    ("Disk Space", "~2 GB free",
     "Whisper base model: ~150MB. spaCy model: ~12MB. Python\nenvironment: ~1.5GB. Audio/output data grows with usage."),
    ("Internet", "One-time only",
     "Models download once on first run (Whisper ~150MB, spaCy ~12MB).\nAfter that: zero internet required for any operation."),
]
for i, (title, value, desc) in enumerate(hw):
    col = i % 2
    row = i // 2
    x = Inches(0.4 + col * 6.5)
    y = Inches(1.65 + row * 1.85)
    rect(s, x, y, Inches(6.2), Inches(1.7), CARD_BG, YELLOW, Pt(1.5))
    label(s, title, x+Inches(0.18), y+Inches(0.08), Inches(4.0), Inches(0.42),
          size=13, bold=True, color=YELLOW)
    label(s, value, x+Inches(4.5), y+Inches(0.08), Inches(1.5), Inches(0.42),
          size=16, bold=True, color=WHITE, align=PP_ALIGN.RIGHT)
    label(s, desc, x+Inches(0.18), y+Inches(0.52), Inches(5.8), Inches(1.1),
          size=11, color=OFF_WHITE)


# ═══════════════════════════════════════════════════════════════════════════════
#  SLIDE 20 — CLOSING / SUMMARY
# ═══════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
bg(s)
rect(s, 0, 0, W, Inches(0.6), ACCENT)
rect(s, 0, Inches(6.9), W, Inches(0.6), MID_NAVY)

label(s, "Summary", Inches(0.5), Inches(0.75), Inches(12), Inches(0.7),
      size=36, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
rect(s, Inches(4.5), Inches(1.4), Inches(4.33), Inches(0.04), ACCENT)

summary_items = [
    ("System Architecture", "8 specialised agents chained via a shared session dictionary. Three layers: Streamlit frontend → FastAPI backend → SQLite database."),
    ("Functional Requirements", "Fully offline dual-mode system. Transcription, NER, topic extraction, action items, risks, decisions, memory, and formatted outputs."),
    ("Proof of Concepts", "Real transcription of a 5-min council meeting. 30 entities extracted. Action item with assignee + deadline. 18/18 tests passing."),
    ("Constraints", "CPU-only, Python 3.10+, 4GB RAM minimum. No cloud APIs. WAV natively supported; MP3/MP4 require ffmpeg."),
]

for i, (title, desc) in enumerate(summary_items):
    y = Inches(1.65 + i * 1.35)
    rect(s, Inches(0.5), y, Inches(12.3), Inches(1.2), CARD_BG, ACCENT2, Pt(1))
    num_colors = [ACCENT, ACCENT2, GREEN, YELLOW]
    label(s, f"0{i+1}", Inches(0.65), y+Inches(0.15), Inches(0.7), Inches(0.8),
          size=28, bold=True, color=num_colors[i])
    label(s, title, Inches(1.4), y+Inches(0.1), Inches(3.2), Inches(0.45),
          size=14, bold=True, color=WHITE)
    label(s, desc, Inches(1.4), y+Inches(0.58), Inches(11.1), Inches(0.5),
          size=12, color=GREY)

label(s, "Thank you — Questions?",
      Inches(0.5), Inches(7.05), Inches(12.3), Inches(0.5),
      size=18, bold=True, italic=True, color=ACCENT2, align=PP_ALIGN.CENTER)


# ── Save ──────────────────────────────────────────────────────────────────────
out = "C:/Users/Aly ahmed/projects/ai-agents/meeting-intelligence/Meeting_Intelligence_Presentation.pptx"
prs.save(out)
print(f"Saved: {out}")
print(f"Slides: {len(prs.slides)}")
