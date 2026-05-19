import os
from collections import Counter

SPACY_MODEL = os.getenv("SPACY_MODEL", "en_core_web_sm")

_nlp = None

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

# Entity labels that are NOT meaningful meeting topics
_NON_TOPIC_LABELS = {"PERSON", "DATE", "TIME", "MONEY", "PERCENT", "CARDINAL", "ORDINAL", "GPE"}

SPEAKER_GAP_THRESHOLD = 1.5


def _load_nlp():
    global _nlp
    if _nlp is None:
        import spacy
        _nlp = spacy.load(SPACY_MODEL)
    return _nlp


def run(session: dict) -> dict:
    language = session.get("language", "en")
    raw_transcript = session.get("raw_transcript", "")
    segments = session.get("segments", [])

    # Speaker turns use timing only — language-independent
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

    nlp = _load_nlp()
    doc = nlp(raw_transcript)

    session["entities"] = _extract_entities(doc)
    session["topics"] = _extract_topics(doc)
    session["sentiment"] = _extract_sentiment(doc, segments)

    return session


def _extract_entities(doc) -> list:
    counter = Counter()
    context_map = {}

    for ent in doc.ents:
        key = (ent.text.strip(), ent.label_)
        counter[key] += 1
        if key not in context_map:
            context_map[key] = ent.sent.text.strip()

    return [
        {
            "text": text,
            "label": label,
            "frequency": freq,
            "context": context_map[(text, label)],
        }
        for (text, label), freq in counter.most_common()
    ]


def _extract_topics(doc) -> list:
    # Build a set of entity texts to exclude from topics
    entity_texts = {
        ent.text.strip().lower()
        for ent in doc.ents
        if ent.label_ in _NON_TOPIC_LABELS
    }

    counter = Counter()
    for chunk in doc.noun_chunks:
        root = chunk.root
        if root.is_stop or root.is_punct or len(chunk.text.strip()) < 3:
            continue
        topic = chunk.text.strip().lower()
        # Skip single-word chunks that are named entities
        if topic in entity_texts:
            continue
        counter[topic] += 1

    return [topic for topic, _ in counter.most_common(10)]


def _extract_sentiment(doc, segments: list) -> dict:
    def _score_text(text: str) -> str:
        tokens = set(text.lower().split())
        pos = len(tokens & _POSITIVE_WORDS)
        neg = len(tokens & _NEGATIVE_WORDS)
        if pos > neg:
            return "positive"
        if neg > pos:
            return "negative"
        return "neutral"

    overall = _score_text(doc.text)

    per_segment = [
        {
            "segment_index": i,
            "score": _score_text(seg["text"]),
            "text_preview": seg["text"][:60],
        }
        for i, seg in enumerate(segments)
    ]

    return {"overall": overall, "per_segment": per_segment}


def _detect_speaker_turns(segments: list) -> list:
    if not segments:
        return []

    turns = []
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

    return turns
