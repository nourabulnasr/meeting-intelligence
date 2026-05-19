import os
from pathlib import Path

WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL_SIZE", "base")
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")
MODELS_DIR = str(Path("models/whisper").resolve())

_model = None


def _load_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        _model = WhisperModel(
            WHISPER_MODEL_SIZE,
            device=WHISPER_DEVICE,
            compute_type="int8",
            download_root=MODELS_DIR,
        )
    return _model


def run(session: dict) -> dict:
    audio_path = session.get("audio_path")
    if not audio_path or not Path(audio_path).exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    model = _load_model()

    segments_iter, info = model.transcribe(
        audio_path,
        beam_size=5,
        language=None,        # auto-detect
        vad_filter=True,      # skip silent parts
    )

    segments = []
    text_parts = []

    for seg in segments_iter:
        seg_data = {
            "start": round(seg.start, 2),
            "end":   round(seg.end, 2),
            "text":  seg.text.strip(),
        }
        # Whisper confidence signals — used by evaluation_agent Tier 1
        if hasattr(seg, "avg_logprob") and seg.avg_logprob is not None:
            seg_data["avg_logprob"] = round(float(seg.avg_logprob), 3)
        if hasattr(seg, "no_speech_prob") and seg.no_speech_prob is not None:
            seg_data["no_speech_prob"] = round(float(seg.no_speech_prob), 3)
        segments.append(seg_data)
        text_parts.append(seg.text.strip())

    raw_transcript = " ".join(text_parts)

    # Update duration from Whisper's info if Input Agent couldn't get it
    if session["duration_s"] == 0.0:
        session["duration_s"] = round(info.duration, 2)

    session["raw_transcript"] = raw_transcript
    session["segments"] = segments
    session["language"] = info.language

    return session
