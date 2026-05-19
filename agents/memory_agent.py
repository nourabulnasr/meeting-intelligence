import json
from core import database


def run(session: dict) -> dict:
    title = _generate_title(session)

    meeting_id = database.insert_full_session(
        session_id=session["session_id"],
        title=title,
        duration_s=session.get("duration_s", 0.0),
        language=session.get("language", "en"),
        audio_path=session.get("audio_path", ""),
        raw_text=session.get("raw_transcript", ""),
        segments_json=json.dumps(session.get("segments", [])),
        word_count=len(session.get("raw_transcript", "").split()),
        speaker_turns=session.get("speaker_turns", []),
        entities=session.get("entities", []),
    )

    session["meeting_id"] = meeting_id
    return session


def _generate_title(session: dict) -> str:
    entities = session.get("entities", [])
    topics = session.get("topics", [])

    # Prefer ORG/PRODUCT entities — they make the most specific titles
    org_entities = [e for e in entities if e["label"] in ("ORG", "PRODUCT")]
    if org_entities:
        anchor = max(org_entities, key=lambda e: e["frequency"])["text"].title()
        for t in topics:
            if len(t.split()) >= 2:
                return f"{anchor} — {t.title()}"
        return anchor

    # Prefer multi-word topics (more descriptive than single words)
    for t in topics:
        if len(t.split()) >= 2 and len(t) >= 8:
            return t.title()

    # Single-word topic fallback
    if topics:
        return topics[0].title()

    # Last resort: readable session ID prefix
    return f"Meeting {session['session_id'][:8].upper()}"
