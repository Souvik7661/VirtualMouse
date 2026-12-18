import React, { useRef, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useStore } from "../store/useStore";

const containerVariants = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: {
      staggerChildren: 0.05,
      delayChildren: 0.02
    }
  }
};

const itemVariants = {
  hidden: { opacity: 0, y: 15 },
  show: { 
    opacity: 1, 
    y: 0, 
    transition: { type: "spring", stiffness: 260, damping: 22 } 
  }
};

function PulseRing({ active }) {
  return (
    <div style={{ position: "relative", width: 90, height: 90, display: "flex", alignItems: "center", justifyContent: "center" }}>
      <AnimatePresence>
        {active && (
          <>
            <motion.div
              initial={{ scale: 0.8, opacity: 0.5 }}
              animate={{ scale: [1, 2.2], opacity: [0.5, 0] }}
              exit={{ opacity: 0 }}
              transition={{ duration: 1.6, repeat: Infinity, ease: "easeOut" }}
              style={{ position: "absolute", width: 90, height: 90, borderRadius: "50%", border: "2px solid var(--cyan)", boxShadow: "0 0 10px var(--cyan)" }}
            />
            <motion.div
              initial={{ scale: 0.8, opacity: 0.4 }}
              animate={{ scale: [1, 1.8], opacity: [0.4, 0] }}
              exit={{ opacity: 0 }}
              transition={{ duration: 1.6, repeat: Infinity, ease: "easeOut", delay: 0.5 }}
              style={{ position: "absolute", width: 90, height: 90, borderRadius: "50%", border: "2px solid var(--violet)", boxShadow: "0 0 10px var(--violet)" }}
            />
          </>
        )}
      </AnimatePresence>
      
      <motion.div 
        animate={{
          background: active
            ? "linear-gradient(135deg, var(--cyan), var(--violet))"
            : "var(--bg-elevated)",
          borderColor: active ? "var(--cyan)" : "var(--border)",
          boxShadow: active ? "0 0 30px var(--cyan-glow), inset 0 0 15px rgba(255,255,255,0.2)" : "none",
          scale: active ? 1.1 : 1
        }}
        transition={{ type: "spring", stiffness: 350, damping: 20 }}
        style={{
          width: 70, height: 70, borderRadius: "50%",
          border: "2px solid var(--border)",
          display: "flex", alignItems: "center", justifyContent: "center",
          fontSize: 28,
          zIndex: 2,
        }}
      >
        🎙
      </motion.div>
    </div>
  );
}

function CommandLog() {
  const { commandHistory } = useStore();
  const ref = useRef(null);

  useEffect(() => {
    if (ref.current) {
      ref.current.scrollTop = ref.current.scrollHeight;
    }
  }, [commandHistory.length]);

  return (
    <div ref={ref} style={{ maxHeight: 320, overflowY: "auto", paddingRight: 4 }}>
      <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        <AnimatePresence initial={false}>
          {commandHistory.length === 0 ? (
            <motion.p 
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              style={{ color: "var(--text-muted)", fontSize: 12, padding: "12px 0", textAlign: "center" }}
            >
              Say a command to get started…
            </motion.p>
          ) : (
            commandHistory.map((entry, i) => {
              const isUser = entry.type === "command";
              return (
                <motion.div
                  key={entry.time + "-" + i}
                  initial={{ opacity: 0, y: 10, scale: 0.95 }}
                  animate={{ opacity: 1, y: 0, scale: 1 }}
                  transition={{ type: "spring", stiffness: 350, damping: 25 }}
                  style={{
                    display: "flex",
                    justifyContent: isUser ? "flex-end" : "flex-start",
                    width: "100%",
                  }}
                >
                  <div style={{
                    maxWidth: "85%",
                    padding: "10px 14px",
                    borderRadius: 12,
                    background: isUser 
                      ? "linear-gradient(135deg, rgba(0, 245, 255, 0.08), rgba(0, 245, 255, 0.02))"
                      : "linear-gradient(135deg, rgba(124, 58, 237, 0.12), rgba(124, 58, 237, 0.02))",
                    border: `1px solid ${isUser ? "rgba(0, 245, 255, 0.2)" : "rgba(124, 58, 237, 0.25)"}`,
                    boxShadow: isUser ? "0 0 10px rgba(0, 245, 255, 0.02)" : "0 0 10px rgba(124, 58, 237, 0.02)",
                  }}>
                    <div style={{ fontSize: 9, color: "var(--text-muted)", marginBottom: 4, fontFamily: "var(--font-mono)", display: "flex", justifyContent: "space-between", gap: 12 }}>
                      <span style={{ color: isUser ? "var(--cyan)" : "var(--violet-light)", fontWeight: "bold" }}>{isUser ? "YOU" : "JARVIS"}</span>
                      <span>{new Date(entry.time).toLocaleTimeString("en-US", { hour12: false, hour: "2-digit", minute: "2-digit", second: "2-digit" })}</span>
                    </div>
                    <div style={{ fontSize: 12, color: "var(--text-primary)", lineHeight: 1.4 }}>
                      {entry.text}
                    </div>
                  </div>
                </motion.div>
              );
            })
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

const SAMPLE_COMMANDS = [
  "Open Chrome", "Open Finder", "Search for weather today",
  "Search on YouTube lofi music", "Volume up", "Volume down",
  "Take a screenshot", "Close window", "What time is it",
  "Play music", "Scroll down", "Lock screen",
];

export default function VoiceAssist() {
  const { voiceRunning, lastCommand, lastResponse, modules, toggleModule } = useStore();

  return (
    <motion.div 
      variants={containerVariants}
      initial="hidden"
      animate="show"
      style={{ display: "flex", flexDirection: "column", gap: 16 }}
    >
      <motion.div className="page-header" variants={itemVariants}>
        <h1 style={{ background: "linear-gradient(135deg, #fff, var(--cyan))", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>Voice Assistant</h1>
        <p>JARVIS — your AI voice co-pilot. Say commands naturally.</p>
      </motion.div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
        {/* Status panel */}
        <motion.div 
          className="card card--glow" 
          variants={itemVariants}
          style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 16, padding: 32 }}
          whileHover={{ borderColor: "rgba(0,245,255,0.25)", boxShadow: "var(--shadow-card), var(--shadow-glow)" }}
        >
          <PulseRing active={voiceRunning} />
          
          <div style={{ textAlign: "center" }}>
            <div style={{ fontFamily: "var(--font-display)", fontSize: 20, fontWeight: 700, marginBottom: 4 }}>
              {voiceRunning ? "Listening…" : "Voice Inactive"}
            </div>
            <p style={{ fontSize: 12, color: "var(--text-muted)" }}>
              {voiceRunning ? "Speak clearly — JARVIS is ready" : "Enable via the toggle below or press V in camera window"}
            </p>
          </div>

          {/* Last exchange */}
          <AnimatePresence>
            {lastCommand && (
              <motion.div
                initial={{ opacity: 0, scale: 0.95, y: 10 }} 
                animate={{ opacity: 1, scale: 1, y: 0 }}
                exit={{ opacity: 0, scale: 0.95, y: 10 }}
                transition={{ type: "spring", stiffness: 350, damping: 25 }}
                style={{ width: "100%", background: "var(--bg-elevated)", borderRadius: 12, padding: 14, border: "1px solid var(--border)" }}
              >
                <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 6 }}>LAST COMMAND</div>
                <div style={{ fontSize: 13, color: "var(--cyan)", fontStyle: "italic", fontFamily: "var(--font-mono)" }}>"{lastCommand}"</div>
                {lastResponse && (
                  <>
                    <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 6, marginTop: 10 }}>JARVIS RESPONDED</div>
                    <div style={{ fontSize: 12, color: "var(--violet-light)" }}>{lastResponse}</div>
                  </>
                )}
              </motion.div>
            )}
          </AnimatePresence>

          <div className="toggle-row w-full" style={{ justifyContent: "space-between" }}>
            <div>
              <div className="toggle-label">Voice Assistant</div>
              <div className="toggle-desc">Toggle microphone listening</div>
            </div>
            <label className="toggle" id="toggle-voice" style={{ cursor: "pointer" }}>
              <input type="checkbox" checked={modules.voice_assistant} onChange={() => toggleModule("voice_assistant")} />
              <motion.div 
                className="toggle__track"
                animate={{
                  background: modules.voice_assistant 
                    ? "linear-gradient(90deg, var(--cyan-dim), var(--violet))" 
                    : "var(--bg-elevated)",
                  borderColor: modules.voice_assistant ? "transparent" : "var(--border)",
                  boxShadow: modules.voice_assistant ? "0 0 12px var(--cyan-glow)" : "none"
                }}
                transition={{ duration: 0.2 }}
              />
              <motion.div 
                className="toggle__thumb"
                animate={{ x: modules.voice_assistant ? 18 : 0 }}
                transition={{ type: "spring", stiffness: 500, damping: 28 }}
              />
            </label>
          </div>
        </motion.div>

        {/* Command log */}
        <motion.div className="card" variants={itemVariants}>
          <div className="card__title"><span className="card__title-dot" /> Conversation Log</div>
          <CommandLog />
        </motion.div>

        {/* Sample commands */}
        <motion.div className="card" variants={itemVariants}>
          <div className="card__title"><span className="card__title-dot" /> Available Commands</div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
            {SAMPLE_COMMANDS.map((cmd) => (
              <motion.div 
                key={cmd} 
                className="gesture-chip" 
                style={{ fontSize: 11 }}
                whileHover={{ scale: 1.05 }}
              >
                "{cmd}"
              </motion.div>
            ))}
          </div>
        </motion.div>

        {/* How it works */}
        <motion.div className="card" variants={itemVariants}>
          <div className="card__title"><span className="card__title-dot" /> Pipeline</div>
          {[
            { step: "🎙 Microphone", desc: "Captures your voice" },
            { step: "🔊 SpeechRecognition", desc: "Google STT transcribes audio" },
            { step: "🧩 Intent Matching", desc: "Regex rules classify command type" },
            { step: "⚡ Action Execution", desc: "macOS commands via subprocess" },
            { step: "🤖 TTS Response", desc: "pyttsx3 speaks back to you" },
          ].map((s, i) => (
            <div key={i} style={{ display: "flex", gap: 12, padding: "8px 0", borderBottom: "1px solid var(--border)", alignItems: "center" }}>
              <span style={{ fontSize: 16, minWidth: 24 }}>{s.step.split(" ")[0]}</span>
              <div>
                <div style={{ fontSize: 12, fontWeight: 600, color: "var(--text-primary)" }}>{s.step.split(" ").slice(1).join(" ")}</div>
                <div style={{ fontSize: 11, color: "var(--text-muted)" }}>{s.desc}</div>
              </div>
            </div>
          ))}
        </motion.div>
      </div>
    </motion.div>
  );
}
