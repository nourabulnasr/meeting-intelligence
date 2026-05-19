export interface Segment {
  start: number;
  end: number;
  text: string;
  avg_logprob?: number;
  no_speech_prob?: number;
}

export interface Entity {
  text: string;
  label: string;
  frequency: number;
  context: string;
}

export interface SpeakerTurn {
  speaker_id: string;
  start: number;
  end: number;
  text: string;
}

export interface Priority {
  score: number;
  level: "critical" | "high" | "medium" | "low";
}

export interface ActionItem {
  description: string;
  assignee: string | null;
  deadline: string | null;
  priority?: Priority;
  recurring?: boolean;
  // DB fields (when loaded from history)
  id?: number;
  priority_score?: number;
  priority_level?: string;
  status?: string;
}

export interface SentimentSegment {
  segment_index: number;
  score: string;
  text_preview: string;
}

export interface Sentiment {
  overall: string;
  per_segment: SentimentSegment[];
  note?: string;
}

export interface Insights {
  key_decisions: string[];
  action_items: ActionItem[];
  risks: string[];
  open_questions: string[];
  dominant_topics: string[];
  context_references: number;
}

export interface DecisionManifest {
  generate_summary: boolean;
  generate_actions: boolean;
  generate_risks: boolean;
  generate_decisions: boolean;
  generate_questions: boolean;
  include_full_transcript: boolean;
  export_formats: string[];
  meeting_type: string;
  urgency: { score: number; level: string };
}

export interface ListF1 {
  precision: number;
  recall: number;
  f1: number;
}

export interface EvaluationAgents {
  perception: { entity_precision: number; entity_recall: number; entity_f1: number };
  reasoning:  { action_items: ListF1; risks: ListF1; key_decisions: ListF1 };
  sentiment:  { predicted: string; expected: string; correct: boolean; accuracy: number };
}

// ── New 3-tier evaluation types ──────────────────────────────────────────────

export interface IntrinsicMetrics {
  transcription_confidence: number | null;
  compression_ratio: number;
  compression_score: number;
  action_item_completeness: number | null;
  extraction_density_per_10min: number;
  density_score: number;
  entity_types_found: number;
  total_items_extracted: number;
  transcript_word_count: number;
  overall_intrinsic_score: number;
}

export interface LLMJudgeScore {
  score: number;
  reason: string;
}

export interface LLMJudge {
  status: "evaluated" | "skipped" | "error";
  reason?: string;
  entity_extraction?: LLMJudgeScore;
  action_items?: LLMJudgeScore;
  risk_detection?: LLMJudgeScore;
  key_decisions?: LLMJudgeScore;
  sentiment?: LLMJudgeScore;
  meeting_classification?: LLMJudgeScore;
  overall?: LLMJudgeScore;
}

export interface GroundTruthEval {
  status: "evaluated" | "no_match" | "skipped";
  reason?: string;
  matched_case_id?: string;
  matched_case_description?: string;
  match_confidence?: number;
  best_match_confidence?: number;
  agents?: EvaluationAgents;
  overall_score?: number;
}

export interface Evaluation {
  status: "evaluated" | "no_match" | "skipped";
  // New 3-tier structure
  tiers_run?: string[];
  intrinsic?: IntrinsicMetrics;
  llm_judge?: LLMJudge;
  ground_truth?: GroundTruthEval;
  primary_score?: number;
  primary_source?: "llm_judge" | "ground_truth" | "intrinsic";
  // Legacy fields (old single-tier format)
  matched_case_id?: string;
  matched_case_description?: string;
  match_confidence?: number;
  agents?: EvaluationAgents;
  overall_score?: number;
  reason?: string;
  best_match_confidence?: number;
}

export interface MeetingResult {
  session_id: string;
  meeting_id: number;
  status: string;
  duration_s: number;
  language: string;
  transcript: string;
  segments: Segment[];
  entities: Entity[];
  topics: string[];
  sentiment: Sentiment;
  speaker_turns: SpeakerTurn[];
  insights: Insights;
  decision_manifest: DecisionManifest;
  summary_md: string;
  file_paths: { markdown: string; json: string } | null;
  evaluation: Evaluation | null;
}

export interface MeetingListItem {
  id: number;
  session_id: string;
  title: string;
  created_at: string;
  duration_s: number | null;
  status: string;
}
