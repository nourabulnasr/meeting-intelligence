from contextlib import asynccontextmanager
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from core.database import (
    create_schema,
    get_meetings,
    get_meeting_by_session,
    get_transcript,
    get_action_items,
    get_summary,
)
from core.pipeline import run_pipeline
from api.live import router as live_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_schema()
    yield


app = FastAPI(title="Meeting Intelligence API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",   # Vite dev server
        "http://localhost:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(live_router)


@app.get("/health")
def health():
    return {"status": "ok", "db": "connected"}


@app.post("/meetings/process")
async def process_meeting(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    file_bytes = await file.read()
    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    try:
        session = run_pipeline(file_bytes, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    outputs = session.get("outputs", {})
    insights = session.get("insights", {})

    return {
        "session_id": session["session_id"],
        "meeting_id": session["meeting_id"],
        "status": "complete",
        "duration_s": session["duration_s"],
        "language": session.get("language"),
        "transcript": session["raw_transcript"],
        "segments": session["segments"],
        "entities": session["entities"],
        "topics": session["topics"],
        "sentiment": session["sentiment"],
        "speaker_turns": session["speaker_turns"],
        "insights": insights,
        "decision_manifest": session["decision_manifest"],
        "summary_md": outputs.get("summary_md"),
        "file_paths": outputs.get("file_paths"),
        "evaluation": session.get("evaluation"),
    }


@app.get("/meetings")
def list_meetings(limit: int = 20, offset: int = 0):
    return get_meetings(limit=limit, offset=offset)


@app.get("/meetings/{session_id}")
def get_meeting(session_id: str):
    meeting = get_meeting_by_session(session_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    meeting["transcript"] = get_transcript(meeting["id"])
    meeting["actions"] = get_action_items(meeting["id"])
    meeting["summary"] = get_summary(meeting["id"])
    return meeting


@app.get("/meetings/{session_id}/transcript")
def get_meeting_transcript(session_id: str):
    meeting = get_meeting_by_session(session_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    transcript = get_transcript(meeting["id"])
    if not transcript:
        raise HTTPException(status_code=404, detail="Transcript not yet available")
    return transcript


@app.get("/meetings/{session_id}/actions")
def get_meeting_actions(session_id: str):
    meeting = get_meeting_by_session(session_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return get_action_items(meeting["id"])


@app.get("/meetings/{session_id}/export")
def export_meeting(session_id: str, format: str = "markdown"):
    meeting = get_meeting_by_session(session_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    import os
    from pathlib import Path
    out_dir = Path(os.getenv("OUTPUT_DIR", "data/outputs")) / session_id
    if format == "json":
        path = out_dir / "output.json"
        media = "application/json"
    else:
        path = out_dir / "summary.md"
        media = "text/markdown"

    if not path.exists():
        raise HTTPException(status_code=404, detail="Export file not found")

    return FileResponse(str(path), media_type=media, filename=path.name)
