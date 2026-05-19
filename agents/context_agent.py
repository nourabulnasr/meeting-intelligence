from core import database


def run(session: dict) -> dict:
    meeting_id = session.get("meeting_id")
    entities = session.get("entities", [])

    if not entities:
        session["context_window"] = []
        return session

    entity_texts = [e["text"] for e in entities]

    # Single batch query — replaces the previous N individual round-trips
    related_rows = database.find_meetings_by_entities(entity_texts, exclude_meeting_id=meeting_id)

    # Deduplicate by meeting_id, accumulating shared entity names
    seen: dict[int, dict] = {}
    for row in related_rows:
        mid = row["id"]
        if mid not in seen:
            summary = database.get_summary(mid)
            seen[mid] = {
                "meeting_id": mid,
                "title": row["title"],
                "created_at": row["created_at"],
                "shared_entities": [row["shared_entity"]],
                "summary_excerpt": summary["summary_md"][:300] if summary else None,
            }
        else:
            if row["shared_entity"] not in seen[mid]["shared_entities"]:
                seen[mid]["shared_entities"].append(row["shared_entity"])

    session["context_window"] = list(seen.values())
    return session
