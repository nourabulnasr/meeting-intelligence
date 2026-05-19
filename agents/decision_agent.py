def run(session: dict) -> dict:
    insights = session.get("insights", {})
    duration_s = session.get("duration_s", 0.0)

    meeting_type = _classify_meeting_type(insights)
    urgency_score, urgency_level = _compute_urgency(insights)

    # Full transcript is always available in the TRANSCRIPT tab — never dump it into the summary
    include_transcript = False

    session["decision_manifest"] = {
        "generate_summary": True,
        "generate_actions": len(insights.get("action_items", [])) > 0,
        "generate_risks": len(insights.get("risks", [])) > 0,
        "generate_decisions": len(insights.get("key_decisions", [])) > 0,
        "generate_questions": len(insights.get("open_questions", [])) > 0,
        "include_full_transcript": include_transcript,
        "export_formats": ["markdown", "json"],
        "meeting_type": meeting_type,
        "urgency": {
            "score": urgency_score,
            "level": urgency_level,
        },
    }

    return session


def _classify_meeting_type(insights: dict) -> str:
    actions = len(insights.get("action_items", []))
    decisions = len(insights.get("key_decisions", []))
    risks = len(insights.get("risks", []))
    questions = len(insights.get("open_questions", []))

    if risks >= 3:
        return "risk-review"
    if decisions >= 2:
        return "decision-heavy"
    if questions >= 3:
        return "brainstorm"
    if actions >= 3:
        return "action-planning"
    return "status-update"


def _compute_urgency(insights: dict) -> tuple[int, str]:
    risks = len(insights.get("risks", []))

    # Count action items flagged as critical or high priority
    critical_actions = sum(
        1 for a in insights.get("action_items", [])
        if a.get("priority", {}).get("level") in ("critical", "high")
    )

    urgency_score = (risks * 2) + critical_actions

    if urgency_score >= 8:
        level = "critical"
    elif urgency_score >= 4:
        level = "high"
    elif urgency_score >= 2:
        level = "medium"
    else:
        level = "low"

    return urgency_score, level
