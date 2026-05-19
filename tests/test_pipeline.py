import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
load_dotenv()

from pathlib import Path
from core.pipeline import run_pipeline
from core import database


SPEECH_WAV = Path(__file__).parent / "sample_audio" / "speech_test.wav"


def test_pipeline_returns_complete_session():
    assert SPEECH_WAV.exists(), "Run the project once to generate speech_test.wav"
    session = run_pipeline(SPEECH_WAV.read_bytes(), "speech_test.wav")

    assert session["meeting_id"] is not None
    assert len(session["raw_transcript"]) > 0
    assert len(session["segments"]) > 0
    assert len(session["entities"]) > 0
    assert len(session["topics"]) > 0
    assert session["sentiment"]["overall"] in {"positive", "negative", "neutral"}
    assert "action_items" in session["insights"]
    assert "risks" in session["insights"]
    assert "generate_summary" in session["decision_manifest"]
    assert len(session["outputs"]["summary_md"]) > 0
    print("PASS  test_pipeline_returns_complete_session")


def test_pipeline_persists_to_db():
    session = run_pipeline(SPEECH_WAV.read_bytes(), "speech_test.wav")
    meeting_id = session["meeting_id"]

    meeting = database.get_meeting_by_session(session["session_id"])
    assert meeting is not None
    assert meeting["status"] == "complete"

    transcript = database.get_transcript(meeting_id)
    assert transcript is not None
    assert len(transcript["raw_text"]) > 0

    summary = database.get_summary(meeting_id)
    assert summary is not None
    assert len(summary["summary_md"]) > 0

    print("PASS  test_pipeline_persists_to_db")


def test_pipeline_output_files_exist():
    session = run_pipeline(SPEECH_WAV.read_bytes(), "speech_test.wav")
    file_paths = session["outputs"]["file_paths"]

    assert Path(file_paths["markdown"]).exists()
    assert Path(file_paths["json"]).exists()
    print("PASS  test_pipeline_output_files_exist")


def test_pipeline_context_grows_with_repeated_runs():
    """Second run on same content should find at least one related past meeting."""
    session1 = run_pipeline(SPEECH_WAV.read_bytes(), "speech_test.wav")
    session2 = run_pipeline(SPEECH_WAV.read_bytes(), "speech_test.wav")
    assert session2["insights"]["context_references"] >= 1
    print("PASS  test_pipeline_context_grows_with_repeated_runs")


if __name__ == "__main__":
    tests = [
        test_pipeline_returns_complete_session,
        test_pipeline_persists_to_db,
        test_pipeline_output_files_exist,
        test_pipeline_context_grows_with_repeated_runs,
    ]

    passed = 0
    failed = 0
    for t in tests:
        try:
            t()
            passed += 1
        except Exception as e:
            import traceback
            print(f"FAIL  {t.__name__}: {e}")
            traceback.print_exc()
            failed += 1

    print(f"\n{passed} passed, {failed} failed")
