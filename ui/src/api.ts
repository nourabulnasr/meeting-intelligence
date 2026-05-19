import type { MeetingResult, MeetingListItem } from "./types";

const BASE = "";  // Vite proxy handles /meetings → localhost:8000

export async function processAudio(file: File): Promise<MeetingResult> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${BASE}/meetings/process`, { method: "POST", body: form });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(err.detail ?? `HTTP ${res.status}`);
  }
  return res.json();
}

export async function listMeetings(limit = 30): Promise<MeetingListItem[]> {
  const res = await fetch(`${BASE}/meetings?limit=${limit}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function getMeeting(sessionId: string): Promise<MeetingResult> {
  const res = await fetch(`${BASE}/meetings/${sessionId}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = await res.json();

  // Transform the full meeting response into the same shape as processAudio
  const transcript = data.transcript ?? {};
  const summary = data.summary ?? {};
  const actions = data.actions ?? [];

  return {
    session_id: data.session_id,
    meeting_id: data.id,
    status: data.status,
    duration_s: data.duration_s ?? 0,
    language: data.language ?? "en",
    transcript: transcript.raw_text ?? "",
    segments: JSON.parse(transcript.segments ?? "[]"),
    entities: [],
    topics: JSON.parse(summary.key_topics ?? "[]"),
    sentiment: { overall: "neutral", per_segment: [] },
    speaker_turns: [],
    insights: {
      key_decisions: [],
      action_items: actions.map((a: Record<string, unknown>) => ({
        ...a,
        priority: { score: Number(a.priority_score ?? 0), level: a.priority_level ?? "low" },
      })),
      risks: JSON.parse(typeof summary.risks === "string" ? summary.risks : "[]"),
      open_questions: [],
      dominant_topics: JSON.parse(summary.key_topics ?? "[]"),
      context_references: 0,
    },
    decision_manifest: {
      generate_summary: true,
      generate_actions: actions.length > 0,
      generate_risks: false,
      generate_decisions: false,
      generate_questions: false,
      include_full_transcript: false,
      export_formats: ["markdown", "json"],
      meeting_type: "status-update",
      urgency: { score: 0, level: "low" },
    },
    summary_md: summary.summary_md ?? "",
    file_paths: null,
    evaluation: null,
  };
}

export async function downloadExport(sessionId: string, format: "markdown" | "json"): Promise<Blob> {
  const res = await fetch(`${BASE}/meetings/${sessionId}/export?format=${format}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.blob();
}

export async function startLive(): Promise<{ session_id: string }> {
  const res = await fetch(`${BASE}/live/start`, { method: "POST" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function getLiveStatus(sessionId: string) {
  const res = await fetch(`${BASE}/live/status/${sessionId}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function stopLive(sessionId: string): Promise<MeetingResult> {
  const res = await fetch(`${BASE}/live/stop/${sessionId}`, { method: "POST" });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(err.detail ?? `HTTP ${res.status}`);
  }
  return res.json();
}
