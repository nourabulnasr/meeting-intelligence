import io
import time
import wave
import threading
import numpy as np

SAMPLE_RATE = 16000

# session_id -> recording state
_recordings: dict[str, dict] = {}


def start_recording(session_id: str):
    state = {
        "recording": True,
        "chunks": [],
        "partial_transcript": "",
        "duration_s": 0.0,
        "started_at": time.time(),
        "error": None,
    }
    _recordings[session_id] = state
    t = threading.Thread(target=_record_thread, args=(session_id,), daemon=True)
    t.start()


def _record_thread(session_id: str):
    import sounddevice as sd

    state = _recordings[session_id]
    chunks = []

    def callback(indata, frames, time_info, status):
        if state["recording"]:
            chunks.append(indata.copy())

    block_size = int(SAMPLE_RATE * 0.5)  # 0.5s blocks

    try:
        with sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
            blocksize=block_size,
            callback=callback,
        ):
            while state["recording"]:
                time.sleep(0.1)
                state["chunks"] = chunks[:]
                if chunks:
                    state["duration_s"] = len(chunks) * block_size / SAMPLE_RATE
    except Exception as e:
        state["error"] = str(e)
        state["recording"] = False

    state["chunks"] = chunks


def stop_recording(session_id: str) -> tuple[bytes, str]:
    state = _recordings.get(session_id)
    if not state:
        raise ValueError(f"No active recording for session {session_id}")

    state["recording"] = False
    time.sleep(0.6)  # let thread flush last block

    chunks = state.get("chunks", [])
    if not chunks:
        raise ValueError("No audio was captured — check microphone permissions.")

    audio = np.concatenate(chunks, axis=0).flatten()
    return _to_wav_bytes(audio, SAMPLE_RATE), f"live_{session_id[:8]}.wav"


def get_status(session_id: str) -> dict:
    state = _recordings.get(session_id)
    if not state:
        return {"error": "Session not found", "recording": False}
    return {
        "session_id": session_id,
        "recording": state["recording"],
        "partial_transcript": state["partial_transcript"],
        "duration_s": round(state["duration_s"], 1),
        "error": state.get("error"),
    }


def update_partial_transcript(session_id: str, text: str):
    if session_id in _recordings:
        _recordings[session_id]["partial_transcript"] = text


def get_audio_array(session_id: str) -> np.ndarray | None:
    state = _recordings.get(session_id)
    if not state or not state.get("chunks"):
        return None
    return np.concatenate(state["chunks"], axis=0).flatten()


def cleanup(session_id: str):
    _recordings.pop(session_id, None)


def _to_wav_bytes(audio: np.ndarray, sample_rate: int) -> bytes:
    audio_int16 = np.clip(audio * 32767, -32768, 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio_int16.tobytes())
    return buf.getvalue()
