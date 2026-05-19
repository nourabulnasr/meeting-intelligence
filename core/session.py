import uuid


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
