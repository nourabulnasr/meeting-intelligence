import { useState, useEffect, useCallback } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Sidebar } from "./components/Sidebar";
import { DropZone } from "./components/DropZone";
import { PipelineProgress } from "./components/PipelineProgress";
import { MeetingResults } from "./components/MeetingResults";
import { LiveRecording } from "./components/LiveRecording";
import * as api from "./api";
import type { MeetingResult, MeetingListItem } from "./types";

type AppView = "upload" | "live";

export default function App() {
  const [view, setView] = useState<AppView>("upload");
  const [result, setResult] = useState<MeetingResult | null>(null);
  const [processing, setProcessing] = useState(false);
  const [processingFile, setProcessingFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [history, setHistory] = useState<MeetingListItem[]>([]);

  const refreshHistory = useCallback(async () => {
    try {
      const items = await api.listMeetings();
      setHistory(items);
    } catch {
      /* sidebar failure is non-fatal */
    }
  }, []);

  useEffect(() => {
    refreshHistory();
  }, [refreshHistory]);

  async function handleFile(file: File) {
    setError(null);
    setResult(null);
    setProcessingFile(file);
    setProcessing(true);
    try {
      const data = await api.processAudio(file);
      setResult(data);
      refreshHistory();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Processing failed");
    } finally {
      setProcessing(false);
      setProcessingFile(null);
    }
  }

  async function handleLoadMeeting(sessionId: string) {
    setError(null);
    setResult(null);
    setProcessing(true);
    try {
      const data = await api.getMeeting(sessionId);
      setResult(data);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Could not load meeting");
    } finally {
      setProcessing(false);
    }
  }

  function handleLiveResult(data: MeetingResult) {
    setResult(data);
    setView("upload");
    refreshHistory();
  }

  const showEmpty = !processing && !result;

  return (
    <div style={{ display: "flex", height: "100vh", overflow: "hidden" }}>
      {/* Sidebar */}
      <Sidebar
        history={history}
        onSelect={handleLoadMeeting}
        onNew={() => { setResult(null); setError(null); }}
        activeSessionId={result?.session_id}
      />

      {/* Main */}
      <main style={{
        flex: 1,
        overflowY: "auto",
        display: "flex",
        flexDirection: "column",
        background: "var(--color-base)",
      }}>
        {/* Top bar */}
        <header style={{
          display: "flex",
          alignItems: "center",
          gap: "1rem",
          padding: "1rem 1.5rem",
          borderBottom: "1px solid var(--color-border)",
          background: "var(--color-base)",
          position: "sticky",
          top: 0,
          zIndex: 10,
        }}>
          <div style={{ display: "flex", gap: "0.25rem" }}>
            {(["upload", "live"] as AppView[]).map((v) => (
              <button
                key={v}
                onClick={() => setView(v)}
                style={{
                  padding: "0.35rem 0.85rem",
                  borderRadius: "4px",
                  border: "1px solid",
                  borderColor: view === v ? "var(--color-accent)" : "var(--color-border)",
                  background: view === v ? "var(--color-accent-dim)" : "transparent",
                  color: view === v ? "var(--color-accent)" : "var(--color-muted)",
                  fontFamily: "var(--font-display)",
                  fontSize: "0.75rem",
                  letterSpacing: "0.06em",
                  textTransform: "uppercase",
                  cursor: "pointer",
                  transition: "all 0.15s",
                }}
              >
                {v === "upload" ? "Upload" : "Live Mic"}
              </button>
            ))}
          </div>

          {result && (
            <div style={{ marginLeft: "auto", display: "flex", gap: "0.5rem" }}>
              <button
                onClick={() => { setResult(null); setError(null); }}
                style={{
                  padding: "0.35rem 0.75rem",
                  border: "1px solid var(--color-border)",
                  borderRadius: "4px",
                  background: "transparent",
                  color: "var(--color-muted)",
                  fontSize: "0.75rem",
                  cursor: "pointer",
                }}
              >
                ↩ New
              </button>
            </div>
          )}
        </header>

        {/* Content */}
        <div style={{ flex: 1, padding: "1.5rem" }}>
          <AnimatePresence mode="wait">
            {view === "live" && !result ? (
              <motion.div key="live"
                initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}>
                <LiveRecording onResult={handleLiveResult} />
              </motion.div>
            ) : processing ? (
              <motion.div key="processing"
                initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                <PipelineProgress file={processingFile} />
              </motion.div>
            ) : result ? (
              <motion.div key="results"
                initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}
                transition={{ type: "spring", stiffness: 260, damping: 28 }}>
                <MeetingResults result={result} />
              </motion.div>
            ) : (
              <motion.div key="empty"
                initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                {error && (
                  <div style={{
                    marginBottom: "1rem",
                    padding: "0.75rem 1rem",
                    background: "var(--color-critical-dim)",
                    border: "1px solid var(--color-critical)",
                    borderRadius: "6px",
                    color: "var(--color-critical)",
                    fontSize: "0.85rem",
                    fontFamily: "var(--font-mono)",
                  }}>
                    {error}
                  </div>
                )}
                <DropZone onFile={handleFile} />
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </main>
    </div>
  );
}
