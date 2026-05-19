"""
Three-tier evaluation pipeline.

Tier 1 — Intrinsic (always runs, no external data)
    Measures quality properties of the output itself:
    - transcription_confidence: mean Whisper avg_logprob normalised to 0–1
    - compression_score: how well the summary compresses the transcript (ideal 5–20%)
    - action_item_completeness: fraction of items with both assignee + deadline
    - extraction_density: total items per 10 minutes (too few = missed content)

Tier 2 — LLM Judge (runs when ANTHROPIC_API_KEY is set)
    Sends transcript + all pipeline outputs to Claude Haiku.
    Gets scores 0–1 per output category with one-sentence reasoning.
    This is the most accurate real-world quality signal.

Tier 3 — Ground Truth (runs when ground_truth.json has a matching case)
    Precision / Recall / F1 against manually labelled expected outputs.
    Uses TF-IDF cosine similarity instead of Jaccard — handles paraphrase
    and long texts significantly better.
"""

import os
import re
import json
import math
from pathlib import Path
from collections import Counter

GROUND_TRUTH_PATH = os.getenv("GROUND_TRUTH_PATH", "data/ground_truth.json")
TRANSCRIPT_MATCH_THRESHOLD = 0.55   # TF-IDF cosine to consider a GT case a match
ITEM_MATCH_THRESHOLD = 0.50         # TF-IDF cosine for item-level matching


def run(session: dict) -> dict:
    tiers_run = []
    results = {}

    # ── Tier 1: Intrinsic ────────────────────────────────────────────────────
    results["intrinsic"] = _intrinsic_metrics(session)
    tiers_run.append("intrinsic")

    # ── Tier 2: LLM Judge ────────────────────────────────────────────────────
    if os.getenv("ANTHROPIC_API_KEY"):
        try:
            results["llm_judge"] = _llm_judge(session)
            if results["llm_judge"].get("status") == "evaluated":
                tiers_run.append("llm_judge")
        except Exception as e:
            results["llm_judge"] = {"status": "error", "reason": str(e)}
    else:
        results["llm_judge"] = {"status": "skipped", "reason": "ANTHROPIC_API_KEY not set — add it to .env to enable LLM judge"}

    # ── Tier 3: Ground Truth ─────────────────────────────────────────────────
    ground_truth = _load_ground_truth()
    if ground_truth and ground_truth.get("cases"):
        transcript = session.get("raw_transcript", "")
        best_case, best_score = _find_best_match(transcript, ground_truth["cases"])
        if best_score >= TRANSCRIPT_MATCH_THRESHOLD:
            gt_eval = _evaluate_against_ground_truth(session, best_case)
            gt_eval.update({
                "status": "evaluated",
                "matched_case_id": best_case["id"],
                "matched_case_description": best_case["description"],
                "match_confidence": round(best_score, 3),
            })
            results["ground_truth"] = gt_eval
            tiers_run.append("ground_truth")
        else:
            results["ground_truth"] = {
                "status": "no_match",
                "reason": "Transcript does not closely match any ground truth case.",
                "best_match_confidence": round(best_score, 3),
            }
    else:
        results["ground_truth"] = {
            "status": "skipped",
            "reason": "No ground_truth.json at " + GROUND_TRUTH_PATH,
        }

    # ── Primary score: best available tier ───────────────────────────────────
    if "llm_judge" in tiers_run and results["llm_judge"].get("overall"):
        primary = round(results["llm_judge"]["overall"]["score"], 3)
        source = "llm_judge"
    elif "ground_truth" in tiers_run:
        primary = results["ground_truth"].get("overall_score", 0)
        source = "ground_truth"
    else:
        primary = results["intrinsic"].get("overall_intrinsic_score", 0)
        source = "intrinsic"

    session["evaluation"] = {
        "status": "evaluated",
        "tiers_run": tiers_run,
        "intrinsic": results["intrinsic"],
        "llm_judge": results["llm_judge"],
        "ground_truth": results["ground_truth"],
        "primary_score": primary,
        "primary_source": source,
    }
    return session


# ── Tier 1 ───────────────────────────────────────────────────────────────────

def _intrinsic_metrics(session: dict) -> dict:
    transcript = session.get("raw_transcript", "")
    segments   = session.get("segments", [])
    insights   = session.get("insights", {})
    summary_md = session.get("outputs", {}).get("summary_md", "")
    duration_min = max(session.get("duration_s", 0) / 60, 0.1)

    transcript_words = len(transcript.split())
    clean_summary = re.sub(r"[#*_`\[\]()\-]+", " ", summary_md)
    summary_words = len(clean_summary.split())

    # 1. Transcription confidence from Whisper avg_logprob
    #    avg_logprob is typically -0.1 (great) to -1.5+ (bad)
    #    Normalise: confidence = clamp(1.0 + avg_logprob, 0, 1)
    logprobs = [s["avg_logprob"] for s in segments if "avg_logprob" in s]
    if logprobs:
        mean_logprob = sum(logprobs) / len(logprobs)
        transcription_confidence = round(max(0.0, min(1.0, 1.0 + mean_logprob)), 3)
    else:
        transcription_confidence = None

    # 2. Summary compression
    compression = summary_words / transcript_words if transcript_words else 0
    compression_score = _score_compression(compression)

    # 3. Action item completeness (assignee + deadline both present = 1.0)
    action_items = insights.get("action_items", [])
    if action_items:
        total = sum(
            (0.5 if a.get("assignee") else 0) + (0.5 if a.get("deadline") else 0)
            for a in action_items
        )
        action_completeness = round(total / len(action_items), 3)
    else:
        action_completeness = None

    # 4. Extraction density
    total_items = (
        len(insights.get("action_items", [])) +
        len(insights.get("risks", [])) +
        len(insights.get("key_decisions", [])) +
        len(insights.get("open_questions", []))
    )
    density = round(total_items / duration_min * 10, 1)
    density_score = _score_density(density)

    # 5. Entity type diversity
    entity_labels = {e["label"] for e in session.get("entities", [])}

    # Overall intrinsic score
    scores = [compression_score, density_score]
    if action_completeness is not None:
        scores.append(action_completeness)
    if transcription_confidence is not None:
        scores.append(transcription_confidence)
    overall = round(sum(scores) / len(scores), 3)

    return {
        "transcription_confidence": transcription_confidence,
        "compression_ratio": round(compression, 3),
        "compression_score": round(compression_score, 3),
        "action_item_completeness": action_completeness,
        "extraction_density_per_10min": density,
        "density_score": round(density_score, 3),
        "entity_types_found": len(entity_labels),
        "total_items_extracted": total_items,
        "transcript_word_count": transcript_words,
        "overall_intrinsic_score": overall,
    }


def _score_compression(ratio: float) -> float:
    if 0.05 <= ratio <= 0.20:
        return 1.0
    if 0.03 <= ratio < 0.05 or 0.20 < ratio <= 0.35:
        return 0.7
    if ratio > 0.35:
        return 0.3
    return 0.4


def _score_density(items_per_10min: float) -> float:
    if items_per_10min == 0:
        return 0.2
    if 2 <= items_per_10min <= 10:
        return 1.0
    if 1 <= items_per_10min < 2:
        return 0.6
    return 0.5  # > 10: possibly noisy


# ── Tier 2 ───────────────────────────────────────────────────────────────────

def _llm_judge(session: dict) -> dict:
    import anthropic

    transcript = session.get("raw_transcript", "")
    insights   = session.get("insights", {})
    entities   = session.get("entities", [])
    sentiment  = session.get("sentiment", {})
    manifest   = session.get("decision_manifest", {})

    truncated = transcript[:3000] + ("..." if len(transcript) > 3000 else "")

    prompt = f"""You are evaluating the output of an automated meeting analysis pipeline.
Score each output category from 0.0 to 1.0 (1.0 = perfectly accurate and relevant, 0.0 = completely wrong or empty).

TRANSCRIPT (first 3000 chars):
{truncated}

PIPELINE OUTPUTS:
Entities: {json.dumps([{{"text": e["text"], "label": e["label"]}} for e in entities[:15]], ensure_ascii=False)}
Action items: {json.dumps([{{"description": a["description"], "assignee": a.get("assignee"), "deadline": a.get("deadline")}} for a in insights.get("action_items", [])], ensure_ascii=False)}
Risks: {json.dumps(insights.get("risks", []), ensure_ascii=False)}
Key decisions: {json.dumps(insights.get("key_decisions", []), ensure_ascii=False)}
Open questions: {json.dumps(insights.get("open_questions", []), ensure_ascii=False)}
Sentiment: {sentiment.get("overall", "unknown")}
Meeting type: {manifest.get("meeting_type", "unknown")}

Return ONLY valid JSON in exactly this format, no markdown, no extra text:
{{
  "entity_extraction": {{"score": 0.0, "reason": "one sentence max 15 words"}},
  "action_items": {{"score": 0.0, "reason": "one sentence max 15 words"}},
  "risk_detection": {{"score": 0.0, "reason": "one sentence max 15 words"}},
  "key_decisions": {{"score": 0.0, "reason": "one sentence max 15 words"}},
  "sentiment": {{"score": 0.0, "reason": "one sentence max 15 words"}},
  "meeting_classification": {{"score": 0.0, "reason": "one sentence max 15 words"}},
  "overall": {{"score": 0.0, "reason": "one sentence max 15 words"}}
}}"""

    client = anthropic.Anthropic()
    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=700,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()
    # Strip accidental markdown fences
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    scores = json.loads(raw)
    scores["status"] = "evaluated"
    return scores


# ── Tier 3 ───────────────────────────────────────────────────────────────────

def _load_ground_truth() -> dict | None:
    path = Path(GROUND_TRUTH_PATH)
    if not path.exists():
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _tfidf_cosine(text1: str, text2: str) -> float:
    """TF-IDF cosine similarity — much better than Jaccard for meeting text."""
    t1 = text1.lower().split()
    t2 = text2.lower().split()
    if not t1 or not t2:
        return 0.0

    tf1, tf2 = Counter(t1), Counter(t2)
    vocab = set(tf1) | set(tf2)

    idf = {
        w: math.log(3 / (1 + (1 if tf1[w] else 0) + (1 if tf2[w] else 0)))
        for w in vocab
    }

    def vec(tf):
        n = max(sum(tf.values()), 1)
        return {w: (tf[w] / n) * idf[w] for w in vocab}

    v1, v2 = vec(tf1), vec(tf2)
    dot   = sum(v1[w] * v2[w] for w in vocab)
    norm1 = math.sqrt(sum(x ** 2 for x in v1.values()))
    norm2 = math.sqrt(sum(x ** 2 for x in v2.values()))
    return dot / (norm1 * norm2) if norm1 and norm2 else 0.0


def _find_best_match(transcript: str, cases: list) -> tuple[dict, float]:
    best, best_score = cases[0], 0.0
    for case in cases:
        score = _tfidf_cosine(transcript, case["transcript"])
        if score > best_score:
            best_score, best = score, case
    return best, best_score


def _evaluate_against_ground_truth(session: dict, case: dict) -> dict:
    expected = case["expected"]
    insights = session.get("insights", {})

    perception = _eval_perception(session.get("entities", []), expected.get("entities", []))
    reasoning  = _eval_reasoning(insights, expected)
    sentiment  = _eval_sentiment(
        session.get("sentiment", {}).get("overall", "neutral"),
        expected.get("sentiment", "neutral"),
    )

    all_scores = [
        perception["entity_f1"],
        reasoning["action_items"]["f1"],
        reasoning["risks"]["f1"],
        sentiment["accuracy"],
    ]
    if expected.get("key_decisions"):
        all_scores.append(reasoning["key_decisions"]["f1"])

    return {
        "agents": {"perception": perception, "reasoning": reasoning, "sentiment": sentiment},
        "overall_score": round(sum(all_scores) / len(all_scores), 3),
    }


def _eval_perception(predicted: list, expected: list) -> dict:
    pred = {(e["text"].lower(), e["label"]) for e in predicted}
    exp  = {(e["text"].lower(), e["label"]) for e in expected}
    if not pred and not exp:
        return {"entity_precision": 1.0, "entity_recall": 1.0, "entity_f1": 1.0}
    tp = len(pred & exp)
    p  = tp / len(pred) if pred else 0.0
    r  = tp / len(exp)  if exp  else 0.0
    return {"entity_precision": round(p, 3), "entity_recall": round(r, 3), "entity_f1": round(_f1(p, r), 3)}


def _eval_reasoning(insights: dict, expected: dict) -> dict:
    return {
        "action_items":  _list_f1([a["description"] for a in insights.get("action_items", [])],
                                   [a["description"] for a in expected.get("action_items", [])]),
        "risks":         _list_f1(insights.get("risks", []), expected.get("risks", [])),
        "key_decisions": _list_f1(insights.get("key_decisions", []), expected.get("key_decisions", [])),
    }


def _list_f1(predicted: list, expected: list) -> dict:
    if not predicted and not expected:
        return {"precision": 1.0, "recall": 1.0, "f1": 1.0}
    if not predicted:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}
    if not expected:
        return {"precision": 0.0, "recall": 1.0, "f1": 0.0}

    matched_pred: set[int] = set()
    matched_exp:  set[int] = set()
    for i, pred in enumerate(predicted):
        for j, exp in enumerate(expected):
            if j not in matched_exp and _tfidf_cosine(pred, exp) >= ITEM_MATCH_THRESHOLD:
                matched_pred.add(i)
                matched_exp.add(j)
                break

    tp = len(matched_pred)
    p  = tp / len(predicted)
    r  = tp / len(expected)
    return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(_f1(p, r), 3)}


def _eval_sentiment(predicted: str, expected: str) -> dict:
    correct = predicted == expected
    return {"predicted": predicted, "expected": expected, "correct": correct, "accuracy": 1.0 if correct else 0.0}


def _f1(p: float, r: float) -> float:
    return 2 * p * r / (p + r) if (p + r) else 0.0
