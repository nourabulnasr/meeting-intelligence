import type { Segment, SpeakerTurn } from "../types";

interface TranscriptViewProps {
  transcript: string;
  segments: Segment[];
  speakerTurns: SpeakerTurn[];
}

function formatTime(s: number): string {
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return `${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
}

function speakerColor(id: string): string {
  const colors = [
    "var(--color-accent)",
    "var(--color-success)",
    "var(--color-medium)",
    "var(--color-low)",
    "var(--color-critical)",
  ];
  let hash = 0;
  for (const c of id) hash = (hash * 31 + c.charCodeAt(0)) & 0xffffff;
  return colors[Math.abs(hash) % colors.length];
}

export function TranscriptView({ transcript, segments, speakerTurns }: TranscriptViewProps) {
  if (speakerTurns.length > 0) {
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
        {speakerTurns.map((turn, i) => (
          <div
            key={i}
            style={{
              display: "flex",
              gap: "0.85rem",
              alignItems: "flex-start",
            }}
          >
            {/* Speaker */}
            <div
              style={{
                minWidth: 80,
                flexShrink: 0,
                paddingTop: "0.05rem",
              }}
            >
              <div
                style={{
                  fontSize: "0.65rem",
                  fontFamily: "var(--font-display)",
                  letterSpacing: "0.06em",
                  textTransform: "uppercase",
                  color: speakerColor(turn.speaker_id),
                }}
              >
                {turn.speaker_id}
              </div>
              <div
                style={{
                  fontSize: "0.58rem",
                  color: "var(--color-faint)",
                  fontFamily: "var(--font-mono)",
                }}
              >
                {formatTime(turn.start)}
              </div>
            </div>
            {/* Text */}
            <div
              style={{
                flex: 1,
                fontSize: "0.82rem",
                color: "var(--color-text)",
                lineHeight: 1.6,
                paddingBottom: "0.75rem",
                borderBottom: "1px solid var(--color-border)",
              }}
            >
              {turn.text}
            </div>
          </div>
        ))}
      </div>
    );
  }

  if (segments.length > 0) {
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
        {segments.map((seg, i) => (
          <div
            key={i}
            style={{
              display: "flex",
              gap: "0.85rem",
              alignItems: "flex-start",
            }}
          >
            <div
              style={{
                minWidth: 48,
                flexShrink: 0,
                fontSize: "0.62rem",
                color: "var(--color-faint)",
                fontFamily: "var(--font-mono)",
                paddingTop: "0.15rem",
              }}
            >
              {formatTime(seg.start)}
            </div>
            <div
              style={{
                flex: 1,
                fontSize: "0.82rem",
                color: "var(--color-text)",
                lineHeight: 1.6,
              }}
            >
              {seg.text}
            </div>
          </div>
        ))}
      </div>
    );
  }

  return (
    <div
      style={{
        fontSize: "0.82rem",
        color: "var(--color-text)",
        lineHeight: 1.7,
        whiteSpace: "pre-wrap",
        fontFamily: "var(--font-mono)",
      }}
    >
      {transcript || (
        <span style={{ color: "var(--color-faint)" }}>No transcript available</span>
      )}
    </div>
  );
}
