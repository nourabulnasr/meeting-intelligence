import { useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import type { MeetingResult } from "../types";
import { ActionItemsTable } from "./ActionItemsTable";
import { TranscriptView } from "./TranscriptView";
import { EvaluationPanel } from "./EvaluationPanel";
import { EntitiesGrid } from "./EntitiesGrid";
import * as api from "../api";

interface MeetingResultsProps {
  result: MeetingResult;
}

type Tab = "summary" | "transcript" | "intelligence" | "evaluation";

const TABS: { id: Tab; label: string }[] = [
  { id: "summary", label: "Summary" },
  { id: "transcript", label: "Transcript" },
  { id: "intelligence", label: "Intelligence" },
  { id: "evaluation", label: "Evaluation" },
];

function formatDuration(s: number): string {
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return m > 0 ? `${m}m ${sec}s` : `${sec}s`;
}

function MetaChip({ label, value }: { label: string; value: string }) {
  return (
    <div
      style={{
        padding: "0.25rem 0.6rem",
        background: "var(--color-surface)",
        border: "1px solid var(--color-border)",
        borderRadius: "4px",
        fontSize: "0.65rem",
        fontFamily: "var(--font-mono)",
        display: "flex",
        gap: "0.35rem",
        alignItems: "center",
      }}
    >
      <span style={{ color: "var(--color-faint)" }}>{label}</span>
      <span style={{ color: "var(--color-text)" }}>{value}</span>
    </div>
  );
}

function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <div
      style={{
        fontSize: "0.62rem",
        letterSpacing: "0.1em",
        textTransform: "uppercase",
        color: "var(--color-faint)",
        fontFamily: "var(--font-mono)",
        marginBottom: "0.75rem",
        marginTop: "1.5rem",
      }}
    >
      {children}
    </div>
  );
}

function TopicBadge({ label }: { label: string }) {
  return (
    <span
      style={{
        padding: "0.2rem 0.55rem",
        background: "var(--color-elevated)",
        border: "1px solid var(--color-border)",
        borderRadius: "3px",
        fontSize: "0.72rem",
        color: "var(--color-muted)",
      }}
    >
      {label}
    </span>
  );
}

function RiskItem({ text, index }: { text: string; index: number }) {
  return (
    <div
      style={{
        display: "flex",
        gap: "0.65rem",
        alignItems: "flex-start",
        padding: "0.6rem 0.8rem",
        background: "var(--color-critical-dim)",
        border: "1px solid oklch(0.60 0.22 20 / 0.3)",
        borderRadius: "5px",
        marginBottom: "0.4rem",
      }}
    >
      <span
        style={{
          fontSize: "0.6rem",
          color: "var(--color-critical)",
          fontFamily: "var(--font-mono)",
          paddingTop: "0.1rem",
          flexShrink: 0,
        }}
      >
        {String(index + 1).padStart(2, "0")}
      </span>
      <span style={{ fontSize: "0.82rem", color: "var(--color-text)", lineHeight: 1.45 }}>
        {text}
      </span>
    </div>
  );
}

function DecisionItem({ text }: { text: string }) {
  return (
    <div
      style={{
        display: "flex",
        gap: "0.65rem",
        alignItems: "flex-start",
        padding: "0.5rem 0",
        borderBottom: "1px solid var(--color-border)",
        fontSize: "0.82rem",
        color: "var(--color-text)",
        lineHeight: 1.45,
      }}
    >
      <span style={{ color: "var(--color-accent)", flexShrink: 0 }}>→</span>
      {text}
    </div>
  );
}

export function MeetingResults({ result }: MeetingResultsProps) {
  const [tab, setTab] = useState<Tab>("summary");
  const [downloading, setDownloading] = useState<string | null>(null);

  async function handleDownload(format: "markdown" | "json") {
    if (!result.session_id) return;
    setDownloading(format);
    try {
      const blob = await api.downloadExport(result.session_id, format);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `meeting-${result.session_id.slice(0, 8)}.${format === "markdown" ? "md" : "json"}`;
      a.click();
      URL.revokeObjectURL(url);
    } finally {
      setDownloading(null);
    }
  }

  const urgency = result.decision_manifest?.urgency;
  const meetingType = result.decision_manifest?.meeting_type;
  const urgencyColor =
    urgency?.level === "critical"
      ? "var(--color-critical)"
      : urgency?.level === "high"
      ? "var(--color-high)"
      : urgency?.level === "medium"
      ? "var(--color-medium)"
      : "var(--color-low)";

  return (
    <div style={{ maxWidth: 820, margin: "0 auto" }}>
      {/* Header */}
      <div style={{ marginBottom: "1.75rem" }}>
        <div
          style={{
            fontFamily: "var(--font-display)",
            fontSize: "0.6rem",
            letterSpacing: "0.12em",
            textTransform: "uppercase",
            color: "var(--color-accent)",
            marginBottom: "0.3rem",
          }}
        >
          Results
        </div>
        <h1
          style={{
            fontFamily: "var(--font-display)",
            fontSize: "clamp(1.2rem, 3vw, 1.8rem)",
            letterSpacing: "0.03em",
            textTransform: "uppercase",
            color: "var(--color-text)",
            lineHeight: 1.1,
            marginBottom: "0.75rem",
          }}
        >
          {result.session_id?.slice(0, 8) ?? "Meeting"}
        </h1>

        {/* Meta chips */}
        <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap", alignItems: "center" }}>
          {result.duration_s > 0 && (
            <MetaChip label="duration" value={formatDuration(result.duration_s)} />
          )}
          {result.language && (
            <MetaChip label="lang" value={result.language.toUpperCase()} />
          )}
          {meetingType && (
            <MetaChip label="type" value={meetingType} />
          )}
          {urgency && (
            <div
              style={{
                padding: "0.25rem 0.6rem",
                background: "transparent",
                border: `1px solid ${urgencyColor}`,
                borderRadius: "4px",
                fontSize: "0.65rem",
                fontFamily: "var(--font-mono)",
                color: urgencyColor,
                display: "flex",
                gap: "0.35rem",
              }}
            >
              urgency {urgency.level}
            </div>
          )}
          {result.sentiment?.overall && (
            <MetaChip label="sentiment" value={result.sentiment.overall} />
          )}

          {/* Download buttons */}
          <div style={{ marginLeft: "auto", display: "flex", gap: "0.4rem" }}>
            {(["markdown", "json"] as const).map((fmt) => (
              <button
                key={fmt}
                onClick={() => handleDownload(fmt)}
                disabled={!!downloading}
                style={{
                  padding: "0.25rem 0.6rem",
                  border: "1px solid var(--color-border)",
                  borderRadius: "4px",
                  background: "transparent",
                  color: downloading === fmt ? "var(--color-accent)" : "var(--color-muted)",
                  fontSize: "0.65rem",
                  fontFamily: "var(--font-mono)",
                  cursor: "pointer",
                  opacity: downloading && downloading !== fmt ? 0.5 : 1,
                }}
              >
                ↓ {fmt === "markdown" ? ".md" : ".json"}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Topics */}
      {result.topics?.length > 0 && (
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem", marginBottom: "1.25rem" }}>
          {result.topics.map((t, i) => (
            <TopicBadge key={i} label={t} />
          ))}
        </div>
      )}

      {/* Tabs */}
      <div
        style={{
          display: "flex",
          gap: "0.15rem",
          borderBottom: "1px solid var(--color-border)",
          marginBottom: "1.5rem",
        }}
      >
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            style={{
              padding: "0.5rem 1rem",
              border: "none",
              borderBottom: tab === t.id ? "2px solid var(--color-accent)" : "2px solid transparent",
              background: "transparent",
              color: tab === t.id ? "var(--color-accent)" : "var(--color-muted)",
              fontFamily: "var(--font-display)",
              fontSize: "0.72rem",
              letterSpacing: "0.06em",
              textTransform: "uppercase",
              cursor: "pointer",
              transition: "color 0.15s, border-color 0.15s",
              marginBottom: "-1px",
            }}
          >
            {t.label}
            {t.id === "evaluation" && result.evaluation?.overall_score != null && (
              <span
                style={{
                  marginLeft: "0.4rem",
                  fontSize: "0.58rem",
                  color:
                    result.evaluation.overall_score >= 0.75
                      ? "var(--color-success)"
                      : result.evaluation.overall_score >= 0.5
                      ? "var(--color-medium)"
                      : "var(--color-critical)",
                }}
              >
                {Math.round(result.evaluation.overall_score * 100)}%
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Tab content */}
      <AnimatePresence mode="wait">
        <motion.div
          key={tab}
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.15 }}
        >
          {tab === "summary" && (
            <div>
              {/* Summary markdown */}
              {result.summary_md && (
                <div
                  style={{
                    padding: "1rem 1.25rem",
                    background: "var(--color-surface)",
                    border: "1px solid var(--color-border)",
                    borderRadius: "6px",
                    fontSize: "0.82rem",
                    color: "var(--color-text)",
                    lineHeight: 1.7,
                    whiteSpace: "pre-wrap",
                    marginBottom: "1.5rem",
                    fontFamily: "var(--font-body)",
                  }}
                >
                  {result.summary_md}
                </div>
              )}

              {/* Action items */}
              <SectionLabel>
                Action Items · {result.insights?.action_items?.length ?? 0} · priority ranked
              </SectionLabel>
              <ActionItemsTable items={result.insights?.action_items ?? []} />

              {/* Key decisions */}
              {result.insights?.key_decisions?.length > 0 && (
                <>
                  <SectionLabel>Key Decisions</SectionLabel>
                  <div>
                    {result.insights.key_decisions.map((d, i) => (
                      <DecisionItem key={i} text={d} />
                    ))}
                  </div>
                </>
              )}

              {/* Risks */}
              {result.insights?.risks?.length > 0 && (
                <>
                  <SectionLabel>Risks · {result.insights.risks.length}</SectionLabel>
                  {result.insights.risks.map((r, i) => (
                    <RiskItem key={i} text={r} index={i} />
                  ))}
                </>
              )}

              {/* Open questions */}
              {result.insights?.open_questions?.length > 0 && (
                <>
                  <SectionLabel>Open Questions</SectionLabel>
                  <div style={{ display: "flex", flexDirection: "column", gap: "0.3rem" }}>
                    {result.insights.open_questions.map((q, i) => (
                      <div
                        key={i}
                        style={{
                          fontSize: "0.82rem",
                          color: "var(--color-text)",
                          padding: "0.4rem 0",
                          borderBottom: "1px solid var(--color-border)",
                        }}
                      >
                        <span style={{ color: "var(--color-faint)", marginRight: "0.5rem" }}>
                          ?
                        </span>
                        {q}
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>
          )}

          {tab === "transcript" && (
            <TranscriptView
              transcript={result.transcript}
              segments={result.segments}
              speakerTurns={result.speaker_turns}
            />
          )}

          {tab === "intelligence" && (
            <div>
              <SectionLabel>Entities</SectionLabel>
              <EntitiesGrid entities={result.entities} />

              {result.sentiment?.overall && (
                <>
                  <SectionLabel>Sentiment</SectionLabel>
                  <div
                    style={{
                      padding: "0.75rem 1rem",
                      background: "var(--color-surface)",
                      border: "1px solid var(--color-border)",
                      borderRadius: "6px",
                      fontSize: "0.82rem",
                      color: "var(--color-text)",
                      fontFamily: "var(--font-mono)",
                      marginBottom: "0.75rem",
                    }}
                  >
                    <span style={{ color: "var(--color-faint)" }}>overall </span>
                    {result.sentiment.overall}
                    {result.sentiment.note && (
                      <span style={{ color: "var(--color-muted)", marginLeft: "0.5rem" }}>
                        · {result.sentiment.note}
                      </span>
                    )}
                  </div>
                  {result.sentiment.per_segment?.length > 0 && (
                    <div style={{ display: "flex", flexDirection: "column", gap: "0.4rem" }}>
                      {result.sentiment.per_segment.map((seg, i) => (
                        <div
                          key={i}
                          style={{
                            display: "flex",
                            gap: "0.75rem",
                            alignItems: "baseline",
                            fontSize: "0.75rem",
                            color: "var(--color-muted)",
                            fontFamily: "var(--font-mono)",
                          }}
                        >
                          <span style={{ color: "var(--color-faint)", minWidth: 24 }}>
                            {seg.segment_index}
                          </span>
                          <span
                            style={{
                              color:
                                seg.score === "positive"
                                  ? "var(--color-success)"
                                  : seg.score === "negative"
                                  ? "var(--color-critical)"
                                  : "var(--color-muted)",
                              minWidth: 60,
                            }}
                          >
                            {seg.score}
                          </span>
                          <span style={{ color: "var(--color-text)" }}>{seg.text_preview}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </>
              )}

              {result.insights?.context_references > 0 && (
                <>
                  <SectionLabel>Context References</SectionLabel>
                  <div
                    style={{
                      padding: "0.6rem 0.9rem",
                      background: "var(--color-surface)",
                      border: "1px solid var(--color-border)",
                      borderRadius: "5px",
                      fontSize: "0.78rem",
                      color: "var(--color-muted)",
                      fontFamily: "var(--font-mono)",
                    }}
                  >
                    {result.insights.context_references} similar past meeting
                    {result.insights.context_references !== 1 ? "s" : ""} referenced
                  </div>
                </>
              )}
            </div>
          )}

          {tab === "evaluation" && (
            <div>
              {result.evaluation ? (
                <EvaluationPanel evaluation={result.evaluation} />
              ) : (
                <div
                  style={{
                    padding: "2rem",
                    textAlign: "center",
                    color: "var(--color-faint)",
                    fontSize: "0.8rem",
                    fontFamily: "var(--font-mono)",
                  }}
                >
                  No evaluation data — processed without ground truth
                </div>
              )}
            </div>
          )}
        </motion.div>
      </AnimatePresence>
    </div>
  );
}
