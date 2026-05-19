import { motion } from "motion/react";
import type { ActionItem } from "../types";

interface ActionItemsTableProps {
  items: ActionItem[];
}

const PRIORITY_CONFIG = {
  critical: { color: "var(--color-critical)", bg: "var(--color-critical-dim)", label: "CRITICAL" },
  high: { color: "var(--color-high)", bg: "var(--color-high-dim)", label: "HIGH" },
  medium: { color: "var(--color-medium)", bg: "var(--color-medium-dim)", label: "MED" },
  low: { color: "var(--color-low)", bg: "var(--color-low-dim)", label: "LOW" },
};

function PriorityBadge({ level }: { level: string }) {
  const cfg = PRIORITY_CONFIG[level as keyof typeof PRIORITY_CONFIG] ?? PRIORITY_CONFIG.low;
  return (
    <span
      style={{
        padding: "0.15rem 0.45rem",
        borderRadius: "3px",
        background: cfg.bg,
        color: cfg.color,
        fontSize: "0.58rem",
        fontFamily: "var(--font-display)",
        letterSpacing: "0.08em",
        textTransform: "uppercase",
        whiteSpace: "nowrap",
        flexShrink: 0,
      }}
    >
      {cfg.label}
    </span>
  );
}

export function ActionItemsTable({ items }: ActionItemsTableProps) {
  if (items.length === 0) {
    return (
      <div
        style={{
          padding: "1.5rem",
          textAlign: "center",
          color: "var(--color-faint)",
          fontSize: "0.8rem",
          fontFamily: "var(--font-mono)",
        }}
      >
        No action items extracted
      </div>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
      {items.map((item, i) => {
        const level =
          item.priority?.level ?? item.priority_level ?? "low";
        const score = item.priority?.score ?? item.priority_score ?? 0;

        return (
          <motion.div
            key={i}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.04, type: "spring", stiffness: 300, damping: 28 }}
            style={{
              padding: "0.75rem 0.9rem",
              background: "var(--color-surface)",
              border: "1px solid var(--color-border)",
              borderRadius: "6px",
              display: "flex",
              gap: "0.75rem",
              alignItems: "flex-start",
            }}
          >
            {/* Rank */}
            <div
              style={{
                fontSize: "0.6rem",
                color: "var(--color-faint)",
                fontFamily: "var(--font-mono)",
                paddingTop: "0.1rem",
                minWidth: "1.2rem",
                flexShrink: 0,
              }}
            >
              {String(i + 1).padStart(2, "0")}
            </div>

            {/* Content */}
            <div style={{ flex: 1, minWidth: 0 }}>
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "0.5rem",
                  flexWrap: "wrap",
                  marginBottom: "0.3rem",
                }}
              >
                <PriorityBadge level={level} />
                {item.recurring && (
                  <span
                    style={{
                      fontSize: "0.62rem",
                      color: "var(--color-muted)",
                      fontFamily: "var(--font-mono)",
                    }}
                  >
                    ♻ recurring
                  </span>
                )}
              </div>
              <div
                style={{
                  fontSize: "0.82rem",
                  color: "var(--color-text)",
                  lineHeight: 1.45,
                }}
              >
                {item.description}
              </div>
              <div
                style={{
                  display: "flex",
                  gap: "1rem",
                  marginTop: "0.35rem",
                  fontSize: "0.68rem",
                  color: "var(--color-muted)",
                  fontFamily: "var(--font-mono)",
                  flexWrap: "wrap",
                }}
              >
                {item.assignee && <span>→ {item.assignee}</span>}
                {item.deadline && <span>⏱ {item.deadline}</span>}
                {item.status && <span>· {item.status}</span>}
              </div>
            </div>

            {/* Score */}
            <div
              style={{
                fontSize: "0.68rem",
                color: "var(--color-faint)",
                fontFamily: "var(--font-mono)",
                paddingTop: "0.1rem",
                flexShrink: 0,
              }}
            >
              {score}/10
            </div>
          </motion.div>
        );
      })}
    </div>
  );
}
