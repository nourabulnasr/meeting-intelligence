import json
import os
from pathlib import Path
from datetime import datetime
from core import database

OUTPUT_DIR = os.getenv("OUTPUT_DIR", "data/outputs")

_PRIORITY_LABELS = {
    "critical": "🔴 CRITICAL",
    "high":     "🟠 HIGH",
    "medium":   "🟡 MEDIUM",
    "low":      "🔵 LOW",
}


def run(session: dict) -> dict:
    insights = session.get("insights", {})
    manifest = session.get("decision_manifest", {})
    meeting_id = session.get("meeting_id")
    session_id = session["session_id"]

    summary_md = _build_summary(session, insights, manifest)
    actions = insights.get("action_items", [])

    database.insert_full_output(
        meeting_id=meeting_id,
        summary_md=summary_md,
        key_topics_json=json.dumps(insights.get("dominant_topics", [])),
        risks_json=json.dumps(insights.get("risks", [])),
        action_items=actions,
    )

    out_dir = Path(OUTPUT_DIR) / session_id
    out_dir.mkdir(parents=True, exist_ok=True)

    md_path = out_dir / "summary.md"
    md_path.write_text(summary_md, encoding="utf-8")

    json_path = out_dir / "output.json"
    json_path.write_text(
        json.dumps(_build_json_export(session, insights), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    session["outputs"] = {
        "summary_md": summary_md,
        "actions_json": actions,
        "file_paths": {
            "markdown": str(md_path),
            "json": str(json_path),
        },
    }

    return session


def _build_summary(session: dict, insights: dict, manifest: dict) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    duration_min = round(session.get("duration_s", 0) / 60, 1)
    topics = insights.get("dominant_topics", [])
    title = topics[0].title() if topics else "Meeting"

    urgency = manifest.get("urgency", {})
    meeting_type = manifest.get("meeting_type", "status-update")

    lines = [
        f"# {title}",
        f"**Date:** {now}  |  **Duration:** {duration_min} min  |  **Language:** {session.get('language', 'en').upper()}",
        f"**Type:** {meeting_type.replace('-', ' ').title()}  |  **Urgency:** {urgency.get('level', 'low').upper()}",
        "",
    ]

    if topics:
        lines += ["## Topics", ", ".join(t.title() for t in topics), ""]

    if manifest.get("generate_decisions") and insights.get("key_decisions"):
        lines.append("## Key Decisions")
        for d in insights["key_decisions"]:
            lines.append(f"- {d}")
        lines.append("")

    if manifest.get("generate_actions") and insights.get("action_items"):
        lines.append("## Action Items")
        for item in insights["action_items"]:
            priority_level = item.get("priority", {}).get("level", "low")
            badge = _PRIORITY_LABELS.get(priority_level, "")
            assignee = f" — *{item['assignee']}*" if item.get("assignee") else ""
            deadline = f" (by {item['deadline']})" if item.get("deadline") else ""
            recurring = " ♻️ *recurring*" if item.get("recurring") else ""
            lines.append(f"- {badge} {item['description']}{assignee}{deadline}{recurring}")
        lines.append("")

    if manifest.get("generate_risks") and insights.get("risks"):
        lines.append("## Risks & Concerns")
        for r in insights["risks"]:
            lines.append(f"- {r}")
        lines.append("")

    if manifest.get("generate_questions") and insights.get("open_questions"):
        lines.append("## Open Questions")
        for q in insights["open_questions"]:
            lines.append(f"- {q}")
        lines.append("")

    refs = insights.get("context_references", 0)
    if refs > 0:
        lines += [f"*{refs} related past meeting(s) found in memory.*", ""]

    if manifest.get("include_full_transcript"):
        lines += ["## Full Transcript", session.get("raw_transcript", ""), ""]

    return "\n".join(lines)


def _build_json_export(session: dict, insights: dict) -> dict:
    return {
        "session_id": session["session_id"],
        "meeting_id": session.get("meeting_id"),
        "language": session.get("language"),
        "duration_s": session.get("duration_s"),
        "transcript": session.get("raw_transcript"),
        "entities": session.get("entities", []),
        "topics": session.get("topics", []),
        "sentiment": session.get("sentiment", {}),
        "speaker_turns": session.get("speaker_turns", []),
        "insights": insights,
        "decision_manifest": session.get("decision_manifest", {}),
    }
