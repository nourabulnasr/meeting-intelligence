import { useState, useRef, useCallback, useEffect } from "react";
import { motion, AnimatePresence } from "motion/react";
import * as api from "../api";
import type { MeetingResult } from "../types";

interface LiveRecordingProps {
  onResult: (data: MeetingResult) => void;
}

type Phase = "idle" | "recording" | "stopping" | "error";

function WaveBar({ active, index }: { active: boolean; index: number }) {
  return (
    <motion.div
      animate={
        active
          ? {
              scaleY: [0.3, 1, 0.4, 0.9, 0.2, 1, 0.5],
              transition: {
                repeat: Infinity,
                duration: 0.8 + index * 0.11,
                ease: "easeInOut",
              },
            }
          : { scaleY: 0.15 }
      }
      style={{
        width: 3,
        height: 28,
        borderRadius: 2,
        background: active ? "var(--color-accent)" : "var(--color-border)",
        transformOrigin: "center",
        transition: "background 0.3s",
      }}
    />
  );
}

export function LiveRecording({ onResult }: LiveRecordingProps) {
  const [phase, setPhase] = useState<Phase>("idle");
  const [elapsed, setElapsed] = useState(0);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const mediaRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const stopTimer = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  useEffect(() => {
    return () => {
      stopTimer();
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
      }
    };
  }, [stopTimer]);

  async function startRecording() {
    setError(null);
    try {
      // Get mic access
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      // Tell the backend to create a session
      const { session_id } = await api.startLive();
      setSessionId(session_id);

      // Start MediaRecorder
      const recorder = new MediaRecorder(stream, { mimeType: "audio/webm" });
      chunksRef.current = [];
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      mediaRef.current = recorder;
      recorder.start(1000); // 1s slices

      setPhase("recording");
      setElapsed(0);
      timerRef.current = setInterval(() => setElapsed((e) => e + 1), 1000);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Microphone access denied");
      setPhase("error");
    }
  }

  async function stopRecording() {
    if (!sessionId || !mediaRef.current) return;
    setPhase("stopping");
    stopTimer();

    // Stop MediaRecorder and wait for final chunk
    await new Promise<void>((resolve) => {
      if (!mediaRef.current) return resolve();
      mediaRef.current.onstop = () => resolve();
      mediaRef.current.stop();
    });

    // Stop mic tracks
    streamRef.current?.getTracks().forEach((t) => t.stop());

    try {
      const result = await api.stopLive(sessionId);
      onResult(result);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Processing failed");
      setPhase("error");
    }
  }

  function formatTime(s: number): string {
    const m = Math.floor(s / 60);
    const sec = s % 60;
    return `${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
  }

  return (
    <div style={{ maxWidth: 540, margin: "4rem auto 0" }}>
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
          Live Recording
        </h1>
        <p
          style={{
            marginTop: "0.5rem",
            fontSize: "0.85rem",
            color: "var(--color-muted)",
            lineHeight: 1.6,
          }}
        >
          Record your meeting directly from the microphone. Agents run automatically when you stop.
        </p>
      </div>

      {/* Waveform display */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: "4px",
          height: 60,
          marginBottom: "2rem",
        }}
      >
        {Array.from({ length: 18 }, (_, i) => (
          <WaveBar key={i} active={phase === "recording"} index={i} />
        ))}
      </div>

      {/* Timer */}
      <div
        style={{
          textAlign: "center",
          fontFamily: "var(--font-display)",
          fontSize: "2.5rem",
          letterSpacing: "0.08em",
          color:
            phase === "recording"
              ? "var(--color-accent)"
              : "var(--color-faint)",
          marginBottom: "2rem",
          transition: "color 0.3s",
        }}
      >
        {formatTime(elapsed)}
      </div>

      {/* Controls */}
      <div style={{ display: "flex", justifyContent: "center", gap: "1rem" }}>
        <AnimatePresence mode="wait">
          {phase === "idle" || phase === "error" ? (
            <motion.button
              key="start"
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.9 }}
              whileHover={{ scale: 1.04 }}
              whileTap={{ scale: 0.96 }}
              onClick={startRecording}
              style={{
                padding: "0.8rem 2.5rem",
                background: "var(--color-accent-dim)",
                border: "1px solid var(--color-accent)",
                borderRadius: "6px",
                color: "var(--color-accent)",
                fontFamily: "var(--font-display)",
                fontSize: "0.8rem",
                letterSpacing: "0.1em",
                textTransform: "uppercase",
                cursor: "pointer",
              }}
            >
              ● Start Recording
            </motion.button>
          ) : phase === "recording" ? (
            <motion.button
              key="stop"
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.9 }}
              whileHover={{ scale: 1.04 }}
              whileTap={{ scale: 0.96 }}
              onClick={stopRecording}
              style={{
                padding: "0.8rem 2.5rem",
                background: "var(--color-critical-dim)",
                border: "1px solid var(--color-critical)",
                borderRadius: "6px",
                color: "var(--color-critical)",
                fontFamily: "var(--font-display)",
                fontSize: "0.8rem",
                letterSpacing: "0.1em",
                textTransform: "uppercase",
                cursor: "pointer",
              }}
            >
              ■ Stop &amp; Process
            </motion.button>
          ) : (
            <motion.div
              key="stopping"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              style={{
                display: "flex",
                alignItems: "center",
                gap: "0.75rem",
                color: "var(--color-muted)",
                fontSize: "0.82rem",
                fontFamily: "var(--font-mono)",
              }}
            >
              <motion.div
                animate={{ rotate: 360 }}
                transition={{ repeat: Infinity, duration: 1, ease: "linear" }}
                style={{
                  width: 16,
                  height: 16,
                  border: "2px solid var(--color-accent)",
                  borderTopColor: "transparent",
                  borderRadius: "50%",
                }}
              />
              Processing pipeline…
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Error */}
      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0, y: -4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            style={{
              marginTop: "1.25rem",
              padding: "0.6rem 0.85rem",
              background: "var(--color-critical-dim)",
              border: "1px solid var(--color-critical)",
              borderRadius: "5px",
              color: "var(--color-critical)",
              fontSize: "0.78rem",
              fontFamily: "var(--font-mono)",
            }}
          >
            {error}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Status footer */}
      {phase === "recording" && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          style={{
            marginTop: "1.5rem",
            textAlign: "center",
            fontSize: "0.65rem",
            color: "var(--color-faint)",
            fontFamily: "var(--font-mono)",
            letterSpacing: "0.05em",
          }}
        >
          Session {sessionId?.slice(0, 8)} · recording via browser MediaRecorder
        </motion.div>
      )}
    </div>
  );
}
