import { useState, useRef, useCallback } from "react";
import { motion, AnimatePresence } from "motion/react";

interface DropZoneProps {
  onFile: (file: File) => void;
}

const ACCEPTED = ["audio/mpeg", "audio/wav", "audio/mp4", "audio/ogg", "audio/webm", "audio/flac", "audio/x-m4a", "video/mp4"];
const ACCEPTED_EXT = [".mp3", ".wav", ".m4a", ".ogg", ".webm", ".flac", ".mp4"];

export function DropZone({ onFile }: DropZoneProps) {
  const [dragging, setDragging] = useState(false);
  const [validating, setValidating] = useState(false);
  const [fileError, setFileError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const accept = useCallback(
    (file: File) => {
      setFileError(null);
      const ext = "." + file.name.split(".").pop()?.toLowerCase();
      const ok = ACCEPTED.includes(file.type) || ACCEPTED_EXT.includes(ext);
      if (!ok) {
        setFileError(`Unsupported format: ${file.name}. Use ${ACCEPTED_EXT.join(", ")}`);
        return;
      }
      setValidating(true);
      setTimeout(() => {
        setValidating(false);
        onFile(file);
      }, 300);
    },
    [onFile]
  );

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragging(false);
      const file = e.dataTransfer.files[0];
      if (file) accept(file);
    },
    [accept]
  );

  const onDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(true);
  };

  const onDragLeave = () => setDragging(false);

  const onInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) accept(file);
    e.target.value = "";
  };

  return (
    <div style={{ maxWidth: 640, margin: "4rem auto 0" }}>
      {/* Title */}
      <div style={{ marginBottom: "2.5rem" }}>
        <h1
          style={{
            fontFamily: "var(--font-display)",
            fontSize: "clamp(1.6rem, 4vw, 2.4rem)",
            letterSpacing: "0.04em",
            textTransform: "uppercase",
            color: "var(--color-text)",
            lineHeight: 1.1,
          }}
        >
          Upload Audio
        </h1>
        <p
          style={{
            marginTop: "0.5rem",
            fontSize: "0.85rem",
            color: "var(--color-muted)",
            lineHeight: 1.6,
          }}
        >
          Drop any meeting recording. 9 agents process transcript, entities,
          sentiment, actions, risks, and evaluation automatically.
        </p>
      </div>

      {/* Drop area */}
      <motion.div
        animate={{
          borderColor: dragging
            ? "var(--color-accent)"
            : "var(--color-border)",
          background: dragging
            ? "var(--color-accent-dim)"
            : "var(--color-surface)",
          scale: dragging ? 1.01 : 1,
        }}
        transition={{ duration: 0.15 }}
        onDrop={onDrop}
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onClick={() => inputRef.current?.click()}
        style={{
          border: "1.5px dashed var(--color-border)",
          borderRadius: "10px",
          padding: "3.5rem 2rem",
          textAlign: "center",
          cursor: "pointer",
          userSelect: "none",
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPTED_EXT.join(",")}
          style={{ display: "none" }}
          onChange={onInputChange}
        />

        <AnimatePresence mode="wait">
          {validating ? (
            <motion.div
              key="validating"
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0 }}
            >
              <div
                style={{
                  width: 36,
                  height: 36,
                  border: "2px solid var(--color-accent)",
                  borderTopColor: "transparent",
                  borderRadius: "50%",
                  margin: "0 auto 1rem",
                  animation: "spin 0.7s linear infinite",
                }}
              />
              <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
              <div style={{ color: "var(--color-accent)", fontSize: "0.85rem" }}>
                Validating…
              </div>
            </motion.div>
          ) : (
            <motion.div
              key="idle"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
            >
              {/* Waveform icon */}
              <svg
                width="48"
                height="32"
                viewBox="0 0 48 32"
                style={{ margin: "0 auto 1.25rem", display: "block" }}
              >
                {[3, 7, 12, 18, 24, 30, 36, 42, 45].map((x, i) => {
                  const h = [6, 14, 22, 28, 32, 26, 20, 12, 6][i];
                  return (
                    <rect
                      key={x}
                      x={x}
                      y={(32 - h) / 2}
                      width={2.5}
                      height={h}
                      rx={1.25}
                      fill={dragging ? "var(--color-accent)" : "var(--color-border)"}
                    />
                  );
                })}
              </svg>

              <div
                style={{
                  fontFamily: "var(--font-display)",
                  fontSize: "1rem",
                  letterSpacing: "0.06em",
                  textTransform: "uppercase",
                  color: dragging ? "var(--color-accent)" : "var(--color-text)",
                }}
              >
                {dragging ? "Release to process" : "Drop audio file"}
              </div>
              <div
                style={{
                  marginTop: "0.4rem",
                  fontSize: "0.75rem",
                  color: "var(--color-muted)",
                }}
              >
                or click to browse
              </div>
              <div
                style={{
                  marginTop: "1rem",
                  fontSize: "0.65rem",
                  color: "var(--color-faint)",
                  fontFamily: "var(--font-mono)",
                  letterSpacing: "0.03em",
                }}
              >
                {ACCEPTED_EXT.join("  ·  ")}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>

      {/* Error */}
      <AnimatePresence>
        {fileError && (
          <motion.div
            initial={{ opacity: 0, y: -4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            style={{
              marginTop: "0.75rem",
              padding: "0.6rem 0.85rem",
              background: "var(--color-critical-dim)",
              border: "1px solid var(--color-critical)",
              borderRadius: "5px",
              color: "var(--color-critical)",
              fontSize: "0.78rem",
              fontFamily: "var(--font-mono)",
            }}
          >
            {fileError}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Agent list */}
      <div style={{ marginTop: "2.5rem" }}>
        <div
          style={{
            fontSize: "0.62rem",
            letterSpacing: "0.1em",
            textTransform: "uppercase",
            color: "var(--color-faint)",
            fontFamily: "var(--font-mono)",
            marginBottom: "0.75rem",
          }}
        >
          Pipeline · 9 agents
        </div>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(3, 1fr)",
            gap: "0.4rem",
          }}
        >
          {[
            "Transcription",
            "Perception",
            "Reasoning",
            "Memory",
            "Context",
            "Decision",
            "Output",
            "Evaluation",
            "Live",
          ].map((name) => (
            <div
              key={name}
              style={{
                padding: "0.4rem 0.6rem",
                background: "var(--color-surface)",
                border: "1px solid var(--color-border)",
                borderRadius: "4px",
                fontSize: "0.68rem",
                color: "var(--color-muted)",
                fontFamily: "var(--font-mono)",
                letterSpacing: "0.02em",
              }}
            >
              {name}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
