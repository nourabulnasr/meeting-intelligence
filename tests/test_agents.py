import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
load_dotenv()

import wave
import struct
import math
import tempfile
from pathlib import Path

from core.session import new_session
from agents import (
    input_agent,
    transcription_agent,
    perception_agent,
    reasoning_agent,
    decision_agent,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_wav_bytes(duration_s: int = 2, freq: int = 440) -> bytes:
    sample_rate = 16000
    samples = [
        int(32767 * math.sin(2 * math.pi * freq * t / sample_rate))
        for t in range(sample_rate * duration_s)
    ]
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        path = f.name
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack("<" + "h" * len(samples), *samples))
    data = Path(path).read_bytes()
    os.unlink(path)
    return data


def _speech_bytes() -> bytes:
    path = Path(__file__).parent / "sample_audio" / "speech_test.wav"
    if path.exists():
        return path.read_bytes()
    return _make_wav_bytes(3)


# ── Input Agent ───────────────────────────────────────────────────────────────

def test_input_agent_valid_wav():
    session = new_session()
    session = input_agent.run(session, _make_wav_bytes(), "test.wav")
    assert session["audio_path"] is not None
    assert Path(session["audio_path"]).exists()
    assert session["file_format"] == "wav"
    assert session["duration_s"] == 2.0
    print("PASS  test_input_agent_valid_wav")


def test_input_agent_rejects_bad_format():
    session = new_session()
    try:
        input_agent.run(session, b"fake", "recording.txt")
        assert False, "Should have raised ValueError"
    except ValueError:
        pass
    print("PASS  test_input_agent_rejects_bad_format")


def test_input_agent_empty_file():
    session = new_session()
    try:
        input_agent.run(session, b"", "empty.wav")
    except Exception:
        pass
    print("PASS  test_input_agent_empty_file")


# ── Perception Agent ──────────────────────────────────────────────────────────

def _make_perception_session(transcript: str, segments: list) -> dict:
    session = new_session()
    session["raw_transcript"] = transcript
    session["segments"] = segments
    return session


def test_perception_extracts_person():
    session = _make_perception_session(
        "Ahmed will deliver the report.",
        [{"start": 0.0, "end": 3.0, "text": "Ahmed will deliver the report."}],
    )
    session = perception_agent.run(session)
    labels = [e["label"] for e in session["entities"]]
    assert "PERSON" in labels
    print("PASS  test_perception_extracts_person")


def test_perception_extracts_date():
    session = _make_perception_session(
        "The deadline is Friday.",
        [{"start": 0.0, "end": 2.0, "text": "The deadline is Friday."}],
    )
    session = perception_agent.run(session)
    texts = [e["text"] for e in session["entities"]]
    assert "Friday" in texts
    print("PASS  test_perception_extracts_date")


def test_perception_sentiment_negative():
    session = _make_perception_session(
        "There is a risk the vendor will delay.",
        [{"start": 0.0, "end": 3.0, "text": "There is a risk the vendor will delay."}],
    )
    session = perception_agent.run(session)
    assert session["sentiment"]["overall"] == "negative"
    print("PASS  test_perception_sentiment_negative")


def test_perception_topics_not_empty():
    session = _make_perception_session(
        "We discussed the project budget and the delivery timeline.",
        [{"start": 0.0, "end": 4.0, "text": "We discussed the project budget and the delivery timeline."}],
    )
    session = perception_agent.run(session)
    assert len(session["topics"]) > 0
    print("PASS  test_perception_topics_not_empty")


def test_perception_speaker_turn_detection():
    session = _make_perception_session(
        "First speaker. Second speaker.",
        [
            {"start": 0.0, "end": 2.0, "text": "First speaker."},
            {"start": 4.0, "end": 6.0, "text": "Second speaker."},  # 2s gap → new speaker
        ],
    )
    session = perception_agent.run(session)
    speaker_ids = {t["speaker_id"] for t in session["speaker_turns"]}
    assert len(speaker_ids) == 2
    print("PASS  test_perception_speaker_turn_detection")


# ── Reasoning Agent ───────────────────────────────────────────────────────────

def _reasoning_session(transcript: str, segments: list, entities: list = None) -> dict:
    session = new_session()
    session["raw_transcript"] = transcript
    session["segments"] = segments
    session["entities"] = entities or []
    session["topics"] = []
    session["context_window"] = []
    return session


def test_reasoning_finds_action_with_person():
    session = _reasoning_session(
        "Ahmed will prepare the slides by Friday.",
        [{"start": 0.0, "end": 3.0, "text": "Ahmed will prepare the slides by Friday."}],
        entities=[
            {"text": "Ahmed", "label": "PERSON", "frequency": 1, "context": ""},
            {"text": "Friday", "label": "DATE", "frequency": 1, "context": ""},
        ],
    )
    session = reasoning_agent.run(session)
    actions = session["insights"]["action_items"]
    assert len(actions) == 1
    assert actions[0]["assignee"] == "Ahmed"
    assert actions[0]["deadline"] == "Friday"
    print("PASS  test_reasoning_finds_action_with_person")


def test_reasoning_finds_risk():
    session = _reasoning_session(
        "There is a risk that the vendor may delay delivery.",
        [{"start": 0.0, "end": 3.0, "text": "There is a risk that the vendor may delay delivery."}],
    )
    session = reasoning_agent.run(session)
    assert len(session["insights"]["risks"]) == 1
    print("PASS  test_reasoning_finds_risk")


def test_reasoning_finds_decision():
    session = _reasoning_session(
        "We agreed to use the new vendor for all shipments.",
        [{"start": 0.0, "end": 3.0, "text": "We agreed to use the new vendor for all shipments."}],
    )
    session = reasoning_agent.run(session)
    assert len(session["insights"]["key_decisions"]) == 1
    print("PASS  test_reasoning_finds_decision")


def test_reasoning_no_false_positive_without_person():
    """Sentences with modal verbs but no PERSON entity should not become action items."""
    session = _reasoning_session(
        "Today we need to discuss the project deadline.",
        [{"start": 0.0, "end": 3.0, "text": "Today we need to discuss the project deadline."}],
        entities=[],  # no PERSON
    )
    session = reasoning_agent.run(session)
    assert len(session["insights"]["action_items"]) == 0
    print("PASS  test_reasoning_no_false_positive_without_person")


# ── Decision Agent ────────────────────────────────────────────────────────────

def test_decision_generates_actions_when_present():
    session = new_session()
    session["insights"] = {
        "action_items": [{"description": "Do something", "assignee": None, "deadline": None}],
        "risks": [],
        "key_decisions": [],
        "open_questions": [],
        "dominant_topics": [],
    }
    session["duration_s"] = 60.0
    session = decision_agent.run(session)
    assert session["decision_manifest"]["generate_actions"] is True
    assert session["decision_manifest"]["include_full_transcript"] is False
    print("PASS  test_decision_generates_actions_when_present")


def test_decision_includes_transcript_for_long_meetings():
    session = new_session()
    session["insights"] = {"action_items": [], "risks": [], "key_decisions": [], "open_questions": [], "dominant_topics": []}
    session["duration_s"] = 400.0  # > 5 min
    session = decision_agent.run(session)
    assert session["decision_manifest"]["include_full_transcript"] is True
    print("PASS  test_decision_includes_transcript_for_long_meetings")


# ── Runner ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    tests = [
        test_input_agent_valid_wav,
        test_input_agent_rejects_bad_format,
        test_input_agent_empty_file,
        test_perception_extracts_person,
        test_perception_extracts_date,
        test_perception_sentiment_negative,
        test_perception_topics_not_empty,
        test_perception_speaker_turn_detection,
        test_reasoning_finds_action_with_person,
        test_reasoning_finds_risk,
        test_reasoning_finds_decision,
        test_reasoning_no_false_positive_without_person,
        test_decision_generates_actions_when_present,
        test_decision_includes_transcript_for_long_meetings,
    ]

    passed = 0
    failed = 0
    for t in tests:
        try:
            t()
            passed += 1
        except Exception as e:
            print(f"FAIL  {t.__name__}: {e}")
            failed += 1

    print(f"\n{passed} passed, {failed} failed")
