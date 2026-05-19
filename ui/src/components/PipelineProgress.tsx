import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "motion/react";

interface PipelineProgressProps {
  file: File | null;
}

const AGENTS = [
  { id: "transcription", label: "Transcription", desc: "Faster-Whisper speech-to-text" },
  { id: "perception", label: "Perception", desc: "NER · Topics · Sentiment · Speakers" },
  { id: "reasoning", label: "Reasoning", desc: "Action items · Decisions · Risks · Priority" },
  { id: "memory", label: "Memory", desc: "Persist session to SQLite" },
  { id: "context", label: "Context", desc: "Entity-based meeting similarity" },
  { id: "decision", label: "Decision", desc: "Meeting type · Urgency · Output manifest" },
  { id: "output", label: "Output", desc: "Markdown + JSON export generation" },
  { id: "evaluation", label: "Evaluation", desc: "Ground truth precision · recall · F1" },
];

type AgentStatus = "waiting" | "running" | "done";

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function PipelineProgress({ file }: PipelineProgressProps) {
  const [statuses, setStatuses] = useState<Record<string, AgentStatus>>(
    () => Object.fromEntries(AGENTS.map((a) => [a.id, "waiting" as AgentStatus]))
  );
  const [currentIdx, setCurrentIdx] = useState(0);
  const [elapsed, setElapsed] = useState(0);

  // Animate agents sequentially — purely visual. Real progress is opaque (no SSE).
  // Each agent gets a random dwell time that sums to realistic total.
  useEffect(() => {
    const dwells = [8000, 3500, 2500, 1000, 1200, 1000, 1500, 1800];
    let idx = 0;

    function tick() {
      if (idx >= AGENTS.length) return;
      const agentId = AGENTS[idx].id;
      setCurrentIdx(idx);
      setStatuses((prev) => ({ ...prev, [agentId]: "running" }));
      const t = setTimeout(() => {
        setStatuses((prev) => ({ ...prev, [agentId]: "done" }));
        idx++;
        tick();
      }, dwells[idx] ?? 2000);
      return t;
    }

    const first = setTimeout(tick, 400);
    return () => clearTimeout(first);
  }, []);

  // Wall-clock timer
  useEffect(() => {
    const t = setInterval(() => setElapsed((e) => e + 1), 1000);
    return () => clearInterval(t);
  }, []);

  const done = Object.values(statuses).filter((s) => s === "done").length;
  const pct = Math.round((done / AGENTS.length) * 100);

  return (
    <div style={{ maxWidth: 560, margin: "3rem auto 0" }}>
      {/* Header */}
      <div style={{ marginBottom: "2rem" }}>
        <div
          style={{
            fontFamily: "var(--font-display)",
            fontSize: "0.65rem",
            letterSpacing: "0.12em",
            textTransform: "uppercase",
            color: "var(--color-accent)",
            marginBottom: "0.35rem",
          }}
        >
          Processing
        </div>
        <h2
          style={{
            fontFamily: "var(--font-display)",
            fontSize: "1.4rem",
            letterSpacing: "0.04em",
            textTransform: "uppercase",
            color: "var(--color-text)",
          }}
        >
          {file?.name ?? "Meeting Audio"}
        </h2>
        {file && (
          <div
            style={{
              fontSize: "0.72rem",
              color: "var(--color-muted)",
              fontFamily: "var(--font-mono)",
              marginTop: "0.25rem",
            }}
          >
            {formatSize(file.size)} · {elapsed}s elapsed
          </div>
        )}
      </div>

      {/* Progress bar */}
      <div
        style={{
          height: 2,
          background: "var(--color-border)",
          borderRadius: 1,
          marginBottom: "1.75rem",
          overflow: "hidden",
        }}
      >
        <motion.div
          animate={{ width: `${pct}%` }}
          transition={{ ease: "easeOut", duration: 0.4 }}
          style={{
            height: "100%",
            background: "var(--color-accent)",
            borderRadius: 1,
          }}
        />
      </div>

      {/* Agents */}
      <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
        {AGENTS.map((agent, i) => {
          const status = statuses[agent.id];
          const isActive = status === "running";
          const isDone = status === "done";

          return (
            <motion.div
              key={agent.id}
              initial={{ opacity: 0, x: -6 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.05 }}
              style={{
                display: "flex",
                alignItems: "center",
                gap: "0.75rem",
                padding: "0.6rem 0.85rem",
                borderRadius: "6px",
                background: isActive
                  ? "var(--color-elevated)"
                  : isDone
                  ? "transparent"
                  : "transparent",
                border: isActive
                  ? "1px solid var(--color-border)"
                  : "1px solid transparent",
                transition: "background 0.2s, border-color 0.2s",
              }}
            >
              {/* Status indicator */}
              <div style={{ width: 24, flexShrink: 0, display: "flex", justifyContent: "center" }}>
                <AnimatePresence mode="wait">
                  {isDone ? (
                    <motion.svg
                      key="check"
                      initial={{ scale: 0 }}
                      animate={{ scale: 1 }}
                      transition={{ type: "spring", stiffness: 400, damping: 20 }}
                      width="14"
                      height="14"
                      viewBox="0 0 14 14"
                      fill="none"
                    >
                      <circle cx="7" cy="7" r="6.5" stroke="var(--color-success)" />
                      <path
                        d="M4 7l2 2 4-4"
                        stroke="var(--color-success)"
                        strokeWidth="1.3"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                    </motion.svg>
                  ) : isActive ? (
                    <motion.div
                      key="spin"
                      animate={{ rotate: 360 }}
                      transition={{ repeat: Infinity, duration: 1, ease: "linear" }}
                      style={{
                        width: 14,
                        height: 14,
                        border: "1.5px solid var(--color-accent)",
                        borderTopColor: "transparent",
                        borderRadius: "50%",
                      }}
                    />
                  ) : (
                    <motion.div
                      key="idle"
                      style={{
                        width: 6,
                        height: 6,
                        borderRadius: "50%",
                        background: "var(--color-faint)",
                      }}
                    />
                  )}
                </AnimatePresence>
              </div>

              {/* Agent info */}
              <div style={{ flex: 1, minWidth: 0 }}>
                <div
                  style={{
                    fontSize: "0.8rem",
                    color: isDone
                      ? "var(--color-muted)"
                      : isActive
                      ? "var(--color-text)"
                      : "var(--color-faint)",
                    fontFamily: "var(--font-display)",
                    letterSpacing: "0.05em",
                    textTransform: "uppercase",
                    transition: "color 0.2s",
                  }}
                >
                  {agent.label}
                </div>
                {isActive && (
                  <motion.div
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: "auto" }}
                    exit={{ opacity: 0, height: 0 }}
                    style={{
                      fontSize: "0.68rem",
                      color: "var(--color-muted)",
                      fontFamily: "var(--font-mono)",
                      marginTop: "0.15rem",
                      overflow: "hidden",
                    }}
                  >
                    {agent.desc}
                  </motion.div>
                )}
              </div>

              {/* Step counter */}
              <div
                style={{
                  fontSize: "0.62rem",
                  color: "var(--color-faint)",
                  fontFamily: "var(--font-mono)",
                  flexShrink: 0,
                }}
              >
                {String(i + 1).padStart(2, "0")}/{AGENTS.length}
              </div>
            </motion.div>
          );
        })}
      </div>

      {/* Footer note */}
      <div
        style={{
          marginTop: "1.5rem",
          fontSize: "0.68rem",
          color: "var(--color-faint)",
          fontFamily: "var(--font-mono)",
          textAlign: "center",
        }}
      >
        Running fully offline · no cloud dependency
      </div>
    </div>
  );
}
