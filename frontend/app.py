import os
import time
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

API_BASE = f"http://localhost:{os.getenv('API_PORT', '8000')}"

st.set_page_config(
    page_title="Meeting Intelligence",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🎙️ Meeting Intelligence")
    st.caption("Local · Offline · Multi-Agent")
    st.divider()

    st.subheader("Past Meetings")
    try:
        history = requests.get(f"{API_BASE}/meetings", timeout=5).json()
    except Exception:
        history = []
        st.warning("API not reachable — is the server running?")

    for m in history:
        duration_min = round((m["duration_s"] or 0) / 60, 1)
        label = f"**{m['title'] or 'Untitled'}**\n{m['created_at'][:10]}  ·  {duration_min} min"
        if st.button(label, key=m["session_id"], width="stretch"):
            st.session_state["loaded_session"] = m["session_id"]
            st.session_state.pop("result", None)
            st.rerun()


# ── Load from history ─────────────────────────────────────────────────────────
if st.session_state.get("loaded_session") and not st.session_state.get("result"):
    sid = st.session_state["loaded_session"]
    try:
        data = requests.get(f"{API_BASE}/meetings/{sid}", timeout=10).json()
        transcript_data = data.get("transcript") or {}
        summary_data = data.get("summary") or {}
        actions_data = data.get("actions") or []
        st.session_state["result"] = {
            "session_id": data["session_id"],
            "meeting_id": data["id"],
            "duration_s": data["duration_s"],
            "language": data["language"],
            "transcript": transcript_data.get("raw_text", ""),
            "entities": [],
            "topics": [],
            "sentiment": {},
            "speaker_turns": [],
            "insights": {
                "action_items": actions_data,
                "risks": [],
                "key_decisions": [],
                "open_questions": [],
                "dominant_topics": [],
            },
            "summary_md": summary_data.get("summary_md", ""),
            "file_paths": None,
        }
    except Exception as e:
        st.error(f"Could not load meeting: {e}")


# ── Main tabs ─────────────────────────────────────────────────────────────────
tab_upload, tab_live = st.tabs(["📁 Upload Recording", "🎙️ Live Recording"])


# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — Upload
# ══════════════════════════════════════════════════════════════════════════════
with tab_upload:
    st.header("Upload a Meeting Recording")

    uploaded_file = st.file_uploader(
        "Drop a .wav, .mp3, .m4a, or .mp4 file",
        type=["wav", "mp3", "m4a", "mp4", "ogg", "flac"],
    )

    if st.button("▶ Process Meeting", type="primary", disabled=uploaded_file is None, key="upload_btn"):
        with st.spinner("Running pipeline… this may take a moment for longer recordings."):
            try:
                resp = requests.post(
                    f"{API_BASE}/meetings/process",
                    files={"file": (uploaded_file.name, uploaded_file.getvalue(), "audio/*")},
                    timeout=600,
                )
                if resp.status_code == 200:
                    st.session_state["result"] = resp.json()
                    st.session_state.pop("loaded_session", None)
                    st.rerun()
                else:
                    st.error(f"Error {resp.status_code}: {resp.text}")
            except Exception as e:
                st.error(f"Could not reach API: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Live Recording
# ══════════════════════════════════════════════════════════════════════════════
with tab_live:
    st.header("Live Meeting Recording")

    is_recording = bool(st.session_state.get("live_session_id"))

    col_start, col_stop = st.columns([1, 1])

    with col_start:
        if st.button("🔴 Start Recording", type="primary", disabled=is_recording, key="start_btn"):
            try:
                resp = requests.post(f"{API_BASE}/live/start", timeout=10)
                if resp.status_code == 200:
                    st.session_state["live_session_id"] = resp.json()["session_id"]
                    st.session_state["live_start_time"] = time.time()
                    st.rerun()
                else:
                    st.error(f"Could not start recording: {resp.text}")
            except Exception as e:
                st.error(f"API error: {e}")

    with col_stop:
        if st.button("⏹ Stop & Process", type="secondary", disabled=not is_recording, key="stop_btn"):
            live_sid = st.session_state.get("live_session_id")
            with st.spinner("Stopping recording and running pipeline…"):
                try:
                    resp = requests.post(f"{API_BASE}/live/stop/{live_sid}", timeout=600)
                    st.session_state.pop("live_session_id", None)
                    st.session_state.pop("live_start_time", None)
                    if resp.status_code == 200:
                        st.session_state["result"] = resp.json()
                        st.session_state.pop("loaded_session", None)
                        st.rerun()
                    else:
                        st.error(f"Error {resp.status_code}: {resp.text}")
                except Exception as e:
                    st.error(f"API error: {e}")

    # ── Live status display ───────────────────────────────────────────────────
    if is_recording:
        live_sid = st.session_state["live_session_id"]
        st.divider()

        status_box = st.empty()
        transcript_box = st.empty()

        try:
            status = requests.get(f"{API_BASE}/live/status/{live_sid}", timeout=5).json()
            duration = status.get("duration_s", 0)
            mins = int(duration // 60)
            secs = int(duration % 60)
            partial = status.get("partial_transcript", "")
            error = status.get("error")

            if error:
                status_box.error(f"Recording error: {error}")
            else:
                status_box.markdown(
                    f"### 🔴 Recording  `{mins:02d}:{secs:02d}`\n"
                    f"*Audio is being captured. Press ⏹ Stop & Process when done.*"
                )

            if partial:
                transcript_box.markdown("**Live transcript preview:**\n\n" + partial)
            else:
                transcript_box.caption("Transcript preview appears after ~12 seconds of speech…")

        except Exception:
            status_box.warning("Waiting for recording status…")

        # Auto-refresh every 2 seconds while recording
        time.sleep(2)
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# Results panel (shared by both upload and live modes)
# ══════════════════════════════════════════════════════════════════════════════
result = st.session_state.get("result")

if result and not is_recording:
    st.divider()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Duration", f"{round((result.get('duration_s') or 0)/60, 1)} min")
    c2.metric("Language", (result.get("language") or "—").upper())
    c3.metric("Entities", len(result.get("entities") or []))
    c4.metric("Action Items", len((result.get("insights") or {}).get("action_items") or []))

    r_summary, r_transcript, r_entities, r_export = st.tabs(
        ["📋 Summary", "📝 Transcript", "🔍 Entities & Topics", "⬇️ Export"]
    )

    with r_summary:
        summary_md = result.get("summary_md", "")
        if summary_md:
            st.markdown(summary_md)
        else:
            st.info("No summary generated.")

        insights = result.get("insights") or {}

        actions = insights.get("action_items") or []
        if actions:
            st.subheader("Action Items")
            st.dataframe(
                [{"Task": a.get("description",""), "Assignee": a.get("assignee") or "—", "Deadline": a.get("deadline") or "—"} for a in actions],
                width="stretch",
            )

        risks = insights.get("risks") or []
        if risks:
            st.subheader("Risks & Concerns")
            for r in risks:
                st.warning(r)

    with r_transcript:
        transcript = result.get("transcript", "")
        if transcript:
            speaker_turns = result.get("speaker_turns") or []
            if speaker_turns:
                for turn in speaker_turns:
                    st.markdown(f"**{turn['speaker_id']}** `{turn['start']}s – {turn['end']}s`")
                    st.write(turn["text"])
                    st.divider()
            else:
                st.text_area("Full Transcript", transcript, height=400)
        else:
            st.info("No transcript available.")

    with r_entities:
        col_e, col_t = st.columns(2)
        with col_e:
            st.subheader("Named Entities")
            entities = result.get("entities") or []
            if entities:
                st.dataframe(
                    [{"Entity": e["text"], "Type": e["label"], "Count": e["frequency"]} for e in entities],
                    width="stretch",
                )
            else:
                st.info("No entities found.")
        with col_t:
            st.subheader("Topics")
            for t in (result.get("topics") or []):
                st.markdown(f"- {t.title()}")

        sentiment = result.get("sentiment") or {}
        if sentiment:
            st.subheader("Sentiment")
            overall = sentiment.get("overall", "neutral")
            icon = {"positive": "🟢", "negative": "🔴", "neutral": "🟡"}.get(overall, "⚪")
            st.markdown(f"**Overall:** {icon} {overall.title()}")
            per_seg = sentiment.get("per_segment") or []
            if per_seg:
                st.dataframe(
                    [{"Segment": s["segment_index"], "Sentiment": s["score"], "Preview": s["text_preview"]} for s in per_seg],
                    width="stretch",
                )

    with r_export:
        session_id = result.get("session_id")
        if result.get("file_paths"):
            st.subheader("Download")
            col_md, col_json = st.columns(2)
            with col_md:
                r = requests.get(f"{API_BASE}/meetings/{session_id}/export?format=markdown", timeout=10)
                if r.status_code == 200:
                    st.download_button("⬇️ Summary (.md)", r.content, "summary.md", "text/markdown")
            with col_json:
                r = requests.get(f"{API_BASE}/meetings/{session_id}/export?format=json", timeout=10)
                if r.status_code == 200:
                    st.download_button("⬇️ Full Export (.json)", r.content, "output.json", "application/json")
        else:
            st.info("Export available after processing.")

    if st.button("↩ New recording"):
        st.session_state.pop("result", None)
        st.session_state.pop("loaded_session", None)
        st.rerun()
