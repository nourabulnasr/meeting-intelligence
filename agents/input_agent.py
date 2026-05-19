import os
import shutil
import wave
from pathlib import Path

AUDIO_DIR = os.getenv("AUDIO_DIR", "data/audio")
ALLOWED_EXTENSIONS = {".wav", ".mp3", ".m4a", ".mp4", ".ogg", ".flac"}


def run(session: dict, file_bytes: bytes, filename: str) -> dict:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file format '{ext}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}")

    dest_dir = Path(AUDIO_DIR) / session["session_id"]
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dest_dir / f"original{ext}"

    dest_path.write_bytes(file_bytes)

    duration_s = _get_duration(dest_path, ext)

    session["audio_path"] = str(dest_path)
    session["file_format"] = ext.lstrip(".")
    session["duration_s"] = duration_s

    return session


def _get_duration(path: Path, ext: str) -> float:
    if ext == ".wav":
        try:
            with wave.open(str(path), "rb") as wf:
                frames = wf.getnframes()
                rate = wf.getframerate()
                return frames / float(rate)
        except Exception:
            return 0.0

    # For mp3/m4a/ogg/flac try pydub (requires ffmpeg)
    try:
        from pydub import AudioSegment
        audio = AudioSegment.from_file(str(path))
        return len(audio) / 1000.0
    except Exception:
        # ffmpeg not installed or unsupported — duration will be filled by Whisper
        return 0.0
