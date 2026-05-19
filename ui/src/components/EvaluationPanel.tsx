import { motion } from "motion/react";
import type {
  Evaluation, IntrinsicMetrics, LLMJudge, LLMJudgeScore,
  GroundTruthEval, ListF1,
} from "../types";

// ── Shared primitives ────────────────────────────────────────────────────────

function scoreColor(v: number) {
  if (v >= 0.75) return "var(--color-success)";
  if (v >= 0.50) return "var(--color-medium)";
  return "var(--color-critical)";
}

function Gauge({ value, label, size = 72 }: { value: number; label: string; size?: number }) {
  const r   = size * 0.39;
  const pct = Math.round(value * 100);
  const c   = 2 * Math.PI * r;
  const col = scoreColor(value);
  return (
    <div style={{ textAlign: "center" }}>
      <div style={{ position: "relative", width: size, height: size, margin: "0 auto" }}>
        <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
          <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--color-border)" strokeWidth="5" />
          <motion.circle
            cx={size / 2} cy={size / 2} r={r}
            fill="none" stroke={col} strokeWidth="5" strokeLinecap="round"
            strokeDasharray={`${c}`}
            initial={{ strokeDashoffset: c }}
            animate={{ strokeDashoffset: c * (1 - value) }}
            transition={{ duration: 0.9, ease: "easeOut" }}
            transform={`rotate(-90 ${size / 2} ${size / 2})`}
          />
        </svg>
        <div style={{
          position: "absolute", inset: 0,
          display: "flex", alignItems: "center", justifyContent: "center",
          fontSize: size > 64 ? "1rem" : "0.78rem",
          fontFamily: "var(--font-display)", color: col,
        }}>
          {pct}
        </div>
      </div>
      <div style={{
        marginTop: "0.4rem", fontSize: "0.62rem",
        color: "var(--color-muted)", fontFamily: "var(--font-mono)",
        letterSpacing: "0.04em",
      }}>
        {label}
      </div>
    </div>
  );
}

function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{
      fontSize: "0.62rem", letterSpacing: "0.1em", textTransform: "uppercase",
      color: "var(--color-faint)", fontFamily: "var(--font-mono)", marginBottom: "0.75rem",
    }}>
      {children}
    </div>
  );
}

function TierBadge({ label, active }: { label: string; active: boolean }) {
  return (
    <span style={{
      padding: "0.2rem 0.55rem",
      border: "1px solid",
      borderColor: active ? "var(--color-accent)" : "var(--color-border)",
      borderRadius: "3px",
      fontSize: "0.62rem",
      fontFamily: "var(--font-mono)",
      color: active ? "var(--color-accent)" : "var(--color-faint)",
      background: active ? "var(--color-accent-dim)" : "transparent",
    }}>
      {label}
    </span>
  );
}

// ── Tier 1: Intrinsic ────────────────────────────────────────────────────────

function StatCard({ label, value, score, unit = "" }: {
  label: string; value: string | number | null; score?: number; unit?: string;
}) {
  const col = score != null ? scoreColor(score) : "var(--color-text)";
  return (
    <div style={{
      padding: "0.65rem 0.85rem",
      background: "var(--color-surface)",
      border: "1px solid var(--color-border)",
      borderRadius: "6px",
    }}>
      <div style={{ fontSize: "0.6rem", color: "var(--color-faint)", fontFamily: "var(--font-mono)", marginBottom: "0.3rem", letterSpacing: "0.06em" }}>
        {label}
      </div>
      <div style={{ fontSize: "1.05rem", fontFamily: "var(--font-display)", color: col }}>
        {value == null ? <span style={{ color: "var(--color-faint)", fontSize: "0.75rem" }}>n/a</span> : `${value}${unit}`}
      </div>
    </div>
  );
}

function IntrinsicSection({ data }: { data: IntrinsicMetrics }) {
  const confPct = data.transcription_confidence != null
    ? Math.round(data.transcription_confidence * 100)
    : null;

  return (
    <div>
      <SectionLabel>Tier 1 — Intrinsic Quality Metrics</SectionLabel>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.6rem" }}>
        <StatCard
          label="Transcription Confidence"
          value={confPct != null ? confPct : null}
          score={data.transcription_confidence ?? undefined}
          unit="%"
        />
        <StatCard
          label="Summary Compression"
          value={data.compression_ratio > 0 ? `${Math.round(data.compression_ratio * 100)}%` : null}
          score={data.compression_score}
        />
        <StatCard
          label="Action Item Completeness"
          value={data.action_item_completeness != null ? Math.round(data.action_item_completeness * 100) : null}
          score={data.action_item_completeness ?? undefined}
          unit="%"
        />
        <StatCard
          label="Extraction Density / 10 min"
          value={data.extraction_density_per_10min}
          score={data.density_score}
          unit=" items"
        />
      </div>
      <div style={{
        marginTop: "0.6rem",
        padding: "0.5rem 0.85rem",
        background: "var(--color-surface)",
        border: "1px solid var(--color-border)",
        borderRadius: "6px",
        display: "flex",
        gap: "1.5rem",
        flexWrap: "wrap",
      }}>
        {[
          { label: "words in transcript", value: data.transcript_word_count.toLocaleString() },
          { label: "items extracted", value: data.total_items_extracted },
          { label: "entity types", value: data.entity_types_found },
        ].map(({ label, value }) => (
          <div key={label}>
            <span style={{ fontSize: "0.85rem", fontFamily: "var(--font-display)", color: "var(--color-text)" }}>{value}</span>
            <span style={{ fontSize: "0.62rem", color: "var(--color-faint)", fontFamily: "var(--font-mono)", marginLeft: "0.3rem" }}>{label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

// ── Tier 2: LLM Judge ────────────────────────────────────────────────────────

function ScoreBar({ label, data }: { label: string; data: LLMJudgeScore }) {
  const pct = Math.round(data.score * 100);
  const col = scoreColor(data.score);
  return (
    <div style={{ marginBottom: "0.85rem" }}>
      <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", marginBottom: "0.3rem" }}>
        <div style={{ flex: 1, fontSize: "0.72rem", fontFamily: "var(--font-mono)", color: "var(--color-text)" }}>
          {label}
        </div>
        <div style={{ fontSize: "0.72rem", fontFamily: "var(--font-display)", color: col, minWidth: 32, textAlign: "right" }}>
          {pct}%
        </div>
      </div>
      <div style={{ height: 4, background: "var(--color-border)", borderRadius: 2, overflow: "hidden" }}>
        <motion.div
          style={{ height: "100%", background: col, borderRadius: 2 }}
          initial={{ width: "0%" }}
          animate={{ width: `${pct}%` }}
          transition={{ duration: 0.7, ease: "easeOut" }}
        />
      </div>
      <div style={{
        marginTop: "0.3rem", fontSize: "0.62rem",
        color: "var(--color-faint)", fontFamily: "var(--font-mono)",
        lineHeight: 1.4,
      }}>
        {data.reason}
      </div>
    </div>
  );
}

function LLMJudgeSection({ data }: { data: LLMJudge }) {
  if (data.status === "skipped") {
    return (
      <div>
        <SectionLabel>Tier 2 — LLM Judge</SectionLabel>
        <div style={{
          padding: "0.75rem 1rem",
          background: "var(--color-surface)",
          border: "1px solid var(--color-border)",
          borderRadius: "6px",
          fontSize: "0.75rem",
          color: "var(--color-muted)",
          fontFamily: "var(--font-mono)",
        }}>
          {data.reason}
        </div>
      </div>
    );
  }

  if (data.status === "error") {
    return (
      <div>
        <SectionLabel>Tier 2 — LLM Judge</SectionLabel>
        <div style={{
          padding: "0.75rem 1rem",
          background: "var(--color-critical-dim)",
          border: "1px solid var(--color-critical)",
          borderRadius: "6px",
          fontSize: "0.75rem",
          color: "var(--color-critical)",
          fontFamily: "var(--font-mono)",
        }}>
          LLM judge error: {data.reason}
        </div>
      </div>
    );
  }

  const rows: [string, LLMJudgeScore | undefined][] = [
    ["Entity extraction",      data.entity_extraction],
    ["Action items",           data.action_items],
    ["Risk detection",         data.risk_detection],
    ["Key decisions",          data.key_decisions],
    ["Sentiment",              data.sentiment],
    ["Meeting classification", data.meeting_classification],
  ];

  return (
    <div>
      <SectionLabel>Tier 2 — LLM Judge (Claude Haiku)</SectionLabel>
      {rows.map(([label, d]) => d ? <ScoreBar key={label} label={label} data={d} /> : null)}
    </div>
  );
}

// ── Tier 3: Ground Truth ─────────────────────────────────────────────────────

function F1Row({ label, data }: { label: string; data: ListF1 }) {
  return (
    <div style={{
      display: "flex", alignItems: "center", gap: "0.5rem",
      padding: "0.5rem 0", borderBottom: "1px solid var(--color-border)",
    }}>
      <div style={{ flex: 1, fontSize: "0.75rem", color: "var(--color-text)", fontFamily: "var(--font-mono)" }}>
        {label}
      </div>
      {([["P", data.precision], ["R", data.recall], ["F1", data.f1]] as [string, number][]).map(([k, v]) => (
        <div key={k} style={{
          minWidth: 44, textAlign: "right", fontSize: "0.72rem",
          fontFamily: "var(--font-mono)", color: scoreColor(v),
        }}>
          <span style={{ color: "var(--color-faint)", fontSize: "0.58rem" }}>{k} </span>
          {Math.round(v * 100)}%
        </div>
      ))}
    </div>
  );
}

function GroundTruthSection({ data }: { data: GroundTruthEval }) {
  if (data.status === "skipped" || data.status === "no_match") {
    return (
      <div>
        <SectionLabel>Tier 3 — Ground Truth Comparison</SectionLabel>
        <div style={{
          padding: "0.75rem 1rem",
          background: "var(--color-surface)",
          border: "1px solid var(--color-border)",
          borderRadius: "6px",
          fontSize: "0.75rem",
          color: "var(--color-muted)",
          fontFamily: "var(--font-mono)",
        }}>
          {data.status === "no_match"
            ? `No ground truth match — best similarity ${Math.round((data.best_match_confidence ?? 0) * 100)}% (threshold 55%)`
            : data.reason}
        </div>
      </div>
    );
  }

  const { agents } = data;
  if (!agents) return null;

  return (
    <div>
      <SectionLabel>Tier 3 — Ground Truth Comparison</SectionLabel>
      <div style={{
        padding: "0.6rem 0.85rem", marginBottom: "0.75rem",
        background: "var(--color-surface)", border: "1px solid var(--color-border)",
        borderRadius: "6px", fontSize: "0.72rem", color: "var(--color-muted)", fontFamily: "var(--font-mono)",
      }}>
        <span style={{ color: "var(--color-text)" }}>Matched: </span>
        {data.matched_case_description ?? "—"}
        <span style={{ marginLeft: "0.5rem", color: "var(--color-faint)" }}>
          ({Math.round((data.match_confidence ?? 0) * 100)}% TF-IDF similarity)
        </span>
      </div>

      <div style={{ marginBottom: "0.5rem" }}>
        <div style={{ fontSize: "0.6rem", color: "var(--color-faint)", fontFamily: "var(--font-mono)", marginBottom: "0.4rem" }}>
          PERCEPTION — ENTITY RECOGNITION
        </div>
        <div style={{ display: "flex", gap: "1.5rem", justifyContent: "center" }}>
          <Gauge value={agents.perception.entity_precision} label="Precision" size={60} />
          <Gauge value={agents.perception.entity_recall}   label="Recall"    size={60} />
          <Gauge value={agents.perception.entity_f1}       label="F1"        size={60} />
        </div>
      </div>

      <div style={{ marginTop: "0.75rem" }}>
        <div style={{ fontSize: "0.6rem", color: "var(--color-faint)", fontFamily: "var(--font-mono)", marginBottom: "0.25rem" }}>
          REASONING
        </div>
        <F1Row label="Action Items"  data={agents.reasoning.action_items}  />
        <F1Row label="Risks"         data={agents.reasoning.risks}         />
        <F1Row label="Key Decisions" data={agents.reasoning.key_decisions} />
      </div>

      <div style={{
        marginTop: "0.75rem",
        padding: "0.6rem 0.85rem",
        background: "var(--color-surface)", border: "1px solid var(--color-border)",
        borderRadius: "6px", display: "flex", alignItems: "center", gap: "1rem",
      }}>
        <div style={{ fontSize: "0.6rem", letterSpacing: "0.08em", textTransform: "uppercase", color: "var(--color-faint)", fontFamily: "var(--font-mono)", flexShrink: 0 }}>
          Sentiment
        </div>
        <div style={{ flex: 1, fontSize: "0.75rem", fontFamily: "var(--font-mono)" }}>
          <span style={{ color: "var(--color-muted)" }}>predicted </span>
          <span style={{ color: "var(--color-text)" }}>{agents.sentiment.predicted}</span>
          <span style={{ color: "var(--color-faint)", margin: "0 0.5rem" }}>·</span>
          <span style={{ color: "var(--color-muted)" }}>expected </span>
          <span style={{ color: "var(--color-text)" }}>{agents.sentiment.expected}</span>
        </div>
        <div style={{ fontSize: "0.72rem", fontFamily: "var(--font-mono)", color: agents.sentiment.correct ? "var(--color-success)" : "var(--color-critical)" }}>
          {agents.sentiment.correct ? "✓ correct" : "✗ wrong"}
        </div>
      </div>
    </div>
  );
}

// ── Root component ────────────────────────────────────────────────────────────

export function EvaluationPanel({ evaluation }: { evaluation: Evaluation }) {
  // Handle legacy single-tier format (old meetings loaded from history)
  const isLegacy = !evaluation.tiers_run;

  if (isLegacy) {
    if (evaluation.status === "skipped") {
      return <Empty>{evaluation.reason ?? "no evaluation data"}</Empty>;
    }
    if (evaluation.status === "no_match") {
      return (
        <Empty>
          No ground-truth match — best similarity{" "}
          {evaluation.best_match_confidence != null
            ? `${Math.round(evaluation.best_match_confidence * 100)}%`
            : "—"}{" "}
          (threshold 35%)
        </Empty>
      );
    }
  }

  // New 3-tier format
  const { tiers_run = [], intrinsic, llm_judge, ground_truth, primary_score, primary_source } = evaluation;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.75rem" }}>

      {/* Header: primary score + tier badges */}
      <div style={{ display: "flex", alignItems: "center", gap: "1.25rem", flexWrap: "wrap" }}>
        {primary_score != null && (
          <Gauge value={primary_score} label="Primary Score" size={80} />
        )}
        <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
          <div style={{ fontSize: "0.62rem", color: "var(--color-faint)", fontFamily: "var(--font-mono)" }}>
            SOURCE: <span style={{ color: "var(--color-text)" }}>{primary_source?.replace("_", " ") ?? "—"}</span>
          </div>
          <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
            <TierBadge label="intrinsic"    active={tiers_run.includes("intrinsic")}    />
            <TierBadge label="llm judge"    active={tiers_run.includes("llm_judge")}    />
            <TierBadge label="ground truth" active={tiers_run.includes("ground_truth")} />
          </div>
        </div>
      </div>

      {/* Tier 1 */}
      {intrinsic && <IntrinsicSection data={intrinsic} />}

      {/* Tier 2 */}
      {llm_judge && <LLMJudgeSection data={llm_judge} />}

      {/* Tier 3 */}
      {ground_truth && <GroundTruthSection data={ground_truth} />}

    </div>
  );
}

function Empty({ children }: { children: React.ReactNode }) {
  return (
    <div style={{
      padding: "2rem", textAlign: "center",
      color: "var(--color-muted)", fontSize: "0.8rem", fontFamily: "var(--font-mono)",
    }}>
      {children}
    </div>
  );
}
