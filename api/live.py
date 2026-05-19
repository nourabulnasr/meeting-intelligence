import uuid
import threading
import time

from fastapi import APIRouter, HTTPException
from agents import mic_agent
from core.pipeline import run_pipeline

router = APIRouter(prefix="/live", tags=["live"])

PARTIAL_INTERVAL_S = 12   # transcribe preview every 12 seconds
MIN_AUDIO_S = 4           # don't attempt partial transcription under 4 seconds


@router.post("/start")
def start_live():
    session_id = str(uuid.uuid4())
    mic_agent.start_recording(session_id)

    # Background thread: periodically update partial transcript
    t = threading.Thread(
        target=_partial_transcribe_loop,
        args=(session_id,),
        daemon=True,
    )
    t.start()

    return {"session_id": session_id, "status": "recording"}


@router.get("/status/{session_id}")
def live_status(session_id: str):
    status = mic_agent.get_status(session_id)
    if "error" in status and status["error"] == "Session not found":
        raise HTTPException(status_code=404, detail="Session not found")
    return status


@router.post("/stop/{session_id}")
def stop_live(session_id: str):
    try:
        wav_bytes, filename = mic_agent.stop_recording(session_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        session = run_pipeline(wav_bytes, filename)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        mic_agent.cleanup(session_id)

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


def _partial_transcribe_loop(session_id: str):
    from agents.transcription_agent import _load_model
    import numpy as np

    model = _load_model()
    time.sleep(PARTIAL_INTERVAL_S)

    while True:
        status = mic_agent.get_status(session_id)
        if not status.get("recording"):
            break

        if status["duration_s"] >= MIN_AUDIO_S:
            audio = mic_agent.get_audio_array(session_id)
            if audio is not None:
                try:
                    segments_iter, _ = model.transcribe(
                        audio,
                        beam_size=3,
                        vad_filter=True,
                        language=None,
                    )
                    text = " ".join(s.text.strip() for s in segments_iter)
                    mic_agent.update_partial_transcript(session_id, text)
                except Exception:
                    pass

        time.sleep(PARTIAL_INTERVAL_S)
