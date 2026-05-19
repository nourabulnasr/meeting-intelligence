import { motion, AnimatePresence } from "motion/react";
import type { MeetingListItem } from "../types";

interface SidebarProps {
  history: MeetingListItem[];
  onSelect: (sessionId: string) => void;
  onNew: () => void;
  activeSessionId?: string;
}

function formatDate(iso: string): string {
  const d = new Date(iso);
  const now = new Date();
  const diff = now.getTime() - d.getTime();
  const days = Math.floor(diff / 86400000);
  if (days === 0) return "Today";
  if (days === 1) return "Yesterday";
  if (days < 7) return `${days}d ago`;
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

function formatDuration(s: number | null): string {
  if (!s) return "";
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return m > 0 ? `${m}m ${sec}s` : `${sec}s`;
}

function statusDot(status: string) {
  const color =
    status === "complete"
      ? "var(--color-success)"
      : status === "failed"
      ? "var(--color-danger)"
      : "var(--color-warning)";
  return (
    <span
      style={{
        display: "inline-block",
        width: 6,
        height: 6,
        borderRadius: "50%",
        background: color,
        flexShrink: 0,
        marginTop: 2,
      }}
    />
  );
}

export function Sidebar({ history, onSelect, onNew, activeSessionId }: SidebarProps) {
  return (
    <aside
      style={{
        width: 220,
        flexShrink: 0,
        background: "var(--color-surface)",
        borderRight: "1px solid var(--color-border)",
        display: "flex",
        flexDirection: "column",
        height: "100vh",
        overflow: "hidden",
      }}
    >
      {/* Brand */}
      <div
        style={{
          padding: "1.25rem 1rem 1rem",
          borderBottom: "1px solid var(--color-border)",
        }}
      >
        <div
          style={{
            fontFamily: "var(--font-display)",
            fontSize: "0.85rem",
            letterSpacing: "0.12em",
            textTransform: "uppercase",
            color: "var(--color-accent)",
          }}
        >
          Meeting Intel
        </div>
        <div
          style={{
            fontSize: "0.65rem",
            color: "var(--color-muted)",
            marginTop: "0.1rem",
            fontFamily: "var(--font-mono)",
            letterSpacing: "0.04em",
          }}
        >
          9-agent pipeline
        </div>
      </div>

      {/* New button */}
      <div style={{ padding: "0.75rem 0.75rem 0.5rem" }}>
        <motion.button
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.97 }}
          onClick={onNew}
          style={{
            width: "100%",
            padding: "0.5rem 0.75rem",
            background: "var(--color-accent-dim)",
            border: "1px solid var(--color-accent)",
            borderRadius: "5px",
            color: "var(--color-accent)",
            fontFamily: "var(--font-display)",
            fontSize: "0.7rem",
            letterSpacing: "0.08em",
            textTransform: "uppercase",
            cursor: "pointer",
            textAlign: "left",
          }}
        >
          + New Session
        </motion.button>
      </div>

      {/* History label */}
      <div
        style={{
          padding: "0.25rem 1rem",
          fontSize: "0.6rem",
          letterSpacing: "0.1em",
          textTransform: "uppercase",
          color: "var(--color-faint)",
          fontFamily: "var(--font-mono)",
        }}
      >
        Recent
      </div>

      {/* History list */}
      <div style={{ flex: 1, overflowY: "auto", padding: "0 0.5rem 1rem" }}>
        <AnimatePresence initial={false}>
          {history.length === 0 ? (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              style={{
                padding: "1rem",
                fontSize: "0.75rem",
                color: "var(--color-faint)",
                textAlign: "center",
              }}
            >
              No meetings yet
            </motion.div>
          ) : (
            history.map((item, i) => {
              const active = item.session_id === activeSessionId;
              return (
                <motion.button
                  key={item.session_id}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.03 }}
                  onClick={() => onSelect(item.session_id)}
                  style={{
                    display: "block",
                    width: "100%",
                    textAlign: "left",
                    padding: "0.55rem 0.65rem",
                    borderRadius: "5px",
                    border: active
                      ? "1px solid var(--color-border)"
                      : "1px solid transparent",
                    background: active ? "var(--color-elevated)" : "transparent",
                    cursor: "pointer",
                    marginBottom: "0.15rem",
                    transition: "background 0.12s, border-color 0.12s",
                  }}
                >
                  <div
                    style={{
                      display: "flex",
                      alignItems: "flex-start",
                      gap: "0.4rem",
                    }}
                  >
                    {statusDot(item.status)}
                    <span
                      style={{
                        fontSize: "0.75rem",
                        color: active ? "var(--color-text)" : "var(--color-muted)",
                        lineHeight: 1.35,
                        wordBreak: "break-word",
                        flex: 1,
                      }}
                    >
                      {item.title || "Untitled"}
                    </span>
                  </div>
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      marginTop: "0.25rem",
                      fontSize: "0.62rem",
                      color: "var(--color-faint)",
                      fontFamily: "var(--font-mono)",
                      paddingLeft: "1rem",
                    }}
                  >
                    <span>{formatDate(item.created_at)}</span>
                    {item.duration_s && (
                      <span>{formatDuration(item.duration_s)}</span>
                    )}
                  </div>
                </motion.button>
              );
            })
          )}
        </AnimatePresence>
      </div>
    </aside>
  );
}
