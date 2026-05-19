import re

_ACTION_MODALS = {"will", "shall", "should", "must", "need", "needs", "going to", "have to"}

_RISK_KEYWORDS = {
    "risk", "delay", "delayed", "block", "blocker", "problem", "issue",
    "concern", "fail", "failed", "behind", "late", "miss", "missed",
    "stuck", "unable", "critical", "urgent", "challenge", "difficult",
}

_DECISION_KEYWORDS = {
    "decided", "agreed", "confirmed", "approved", "going with",
    "we will", "we'll", "chosen", "selected", "finalized",
}

_QUESTION_KEYWORDS = {"?", "unclear", "unknown", "need to check", "tbd", "to be decided"}

# Modal → base priority score contribution
_MODAL_SCORES = {
    "must": 3, "shall": 3,
    "will": 2, "going to": 2, "have to": 2,
    "should": 1, "need": 1, "needs": 1,
}

# Date terms implying high urgency
_URGENT_DATE_TERMS = {"today", "tonight", "tomorrow", "asap", "immediately", "now"}
_NEAR_DATE_TERMS = {"this week", "monday", "tuesday", "wednesday", "thursday", "friday"}


def run(session: dict) -> dict:
    segments = session.get("segments", [])
    entities = session.get("entities", [])
    context_window = session.get("context_window", [])

    people = {e["text"].lower() for e in entities if e["label"] == "PERSON"}
    dates = {e["text"].lower(): e["text"] for e in entities if e["label"] == "DATE"}

    action_items = []
    risks = []
    key_decisions = []
    open_questions = []

    for seg in segments:
        text = seg["text"]
        sentences = _split_sentences(text)

        for sentence in sentences:
            s_lower = sentence.lower()

            assignee = _find_assignee(sentence, people)
            deadline = _find_deadline(sentence, dates)

            if _has_any(s_lower, _ACTION_MODALS) and not _is_question(sentence) and assignee:
                priority = _score_priority(s_lower, assignee, deadline, context_window)
                action_items.append({
                    "description": sentence.strip(),
                    "assignee": assignee,
                    "deadline": deadline,
                    "priority": priority,
                    "recurring": False,
                })

            # Require ≥8 words and a second qualifying signal to reduce false positives
            if (_has_any(s_lower, _RISK_KEYWORDS)
                    and len(sentence.split()) >= 8
                    and (_has_any(s_lower, {"project", "deadline", "delivery", "sprint", "release",
                                           "budget", "team", "client", "feature", "timeline",
                                           "task", "milestone", "plan", "scope", "requirement"})
                         or _has_any(s_lower, _RISK_KEYWORDS - {"challenge", "difficult", "issue", "concern"}))):
                risks.append(sentence.strip())

            if _has_any(s_lower, _DECISION_KEYWORDS):
                key_decisions.append(sentence.strip())

            if _is_question(sentence) or _has_any(s_lower, _QUESTION_KEYWORDS):
                open_questions.append(sentence.strip())

    # Flag recurring action items (topics that appeared in past meeting summaries)
    action_items = _flag_recurring(action_items, context_window)

    # Sort by priority score descending
    action_items = sorted(action_items, key=lambda a: a["priority"]["score"], reverse=True)

    session["insights"] = {
        "key_decisions": _dedupe(key_decisions),
        "action_items": _dedupe_actions(action_items),
        "risks": _dedupe(risks)[:20],  # cap at 20 — beyond this it's noise not signal
        "open_questions": _dedupe(open_questions),
        "dominant_topics": session.get("topics", [])[:5],
        "context_references": len(context_window),
    }

    return session


# ─── Priority scoring ──────────────────────────────────────────────────────────

def _score_priority(s_lower: str, assignee, deadline: str | None, context_window: list) -> dict:
    score = 0

    # Modal verb strength (0–3)
    modal_score = 0
    for modal, pts in _MODAL_SCORES.items():
        if modal in s_lower:
            modal_score = max(modal_score, pts)
    score += modal_score

    # Assigned to a specific person (+2)
    if assignee:
        score += 2

    # Has a deadline (+2)
    if deadline:
        score += 2
        dl_lower = deadline.lower()
        if dl_lower in _URGENT_DATE_TERMS:
            score += 2  # extra urgency for today/tomorrow/asap
        elif any(t in dl_lower for t in _NEAR_DATE_TERMS):
            score += 1  # near-term deadline

    # Has related past meetings (context richness +1)
    if context_window:
        score += 1

    score = min(score, 10)

    if score >= 8:
        level = "critical"
    elif score >= 6:
        level = "high"
    elif score >= 4:
        level = "medium"
    else:
        level = "low"

    return {"score": score, "level": level}


def _flag_recurring(action_items: list, context_window: list) -> list:
    """Mark action items whose core words overlap significantly with past meeting summaries."""
    if not context_window:
        return action_items

    past_words = set(
        " ".join(c.get("summary_excerpt", "") or "" for c in context_window).lower().split()
    )

    for item in action_items:
        desc_words = set(item["description"].lower().split())
        if not desc_words:
            continue
        overlap = len(desc_words & past_words) / len(desc_words)
        item["recurring"] = overlap >= 0.5
        # Boost priority for recurring unresolved items
        if item["recurring"]:
            item["priority"]["score"] = min(item["priority"]["score"] + 1, 10)
            if item["priority"]["score"] >= 8:
                item["priority"]["level"] = "critical"
            elif item["priority"]["score"] >= 6:
                item["priority"]["level"] = "high"

    return action_items


# ─── Helpers ───────────────────────────────────────────────────────────────────

def _split_sentences(text: str) -> list[str]:
    parts = re.split(r'(?<=[.!?])\s+', text.strip())
    return [p for p in parts if len(p.strip()) > 5]


def _has_any(text: str, keywords: set) -> bool:
    return any(kw in text for kw in keywords)


def _is_question(text: str) -> bool:
    return text.strip().endswith("?")


def _find_assignee(sentence: str, people: set) -> str | None:
    s_lower = sentence.lower()
    for person in people:
        if person in s_lower:
            idx = s_lower.index(person)
            return sentence[idx: idx + len(person)]
    return None


def _find_deadline(sentence: str, dates: dict) -> str | None:
    s_lower = sentence.lower()
    for date_lower, date_original in dates.items():
        if date_lower in s_lower and date_lower not in {"today", "now"}:
            return date_original
    return None


def _dedupe(items: list) -> list:
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def _dedupe_actions(items: list) -> list:
    seen = set()
    result = []
    for item in items:
        key = item["description"]
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result
