import React, { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useStore } from "../store/useStore";

const MODES = [
  { id: "qwerty",     icon: "⌨",  title: "QWERTY Overlay",      desc: "Virtual keyboard rendered on webcam feed. Hover to type." },
  { id: "gesture",    icon: "✋",  title: "Gesture Alphabet",     desc: "Draw letters in the air. Each motion maps to a character." },
  { id: "predictive", icon: "🧠",  title: "Predictive AI Typing", desc: "AI word prediction + autocomplete with error correction." },
];

const QWERTY_LAYOUT = [
  ["Q","W","E","R","T","Y","U","I","O","P"],
  ["A","S","D","F","G","H","J","K","L",";"],
  ["Z","X","C","V","B","N","M",",",".","/"],
];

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

function KeyboardPreview({ hoveredKey }) {
  return (
    <div style={{ background: "var(--bg-elevated)", borderRadius: 12, padding: 16, border: "1px solid var(--border)" }}>
      {QWERTY_LAYOUT.map((row, ri) => (
        <div key={ri} style={{ display: "flex", gap: 4, justifyContent: "center", marginBottom: 4, paddingLeft: ri * 12 }}>
          {row.map((k) => (
            <motion.div
              key={k}
              animate={{
                background: hoveredKey === k
                  ? "linear-gradient(135deg, var(--cyan-dim), var(--violet))"
                  : "var(--bg-card)",
                borderColor: hoveredKey === k ? "var(--cyan)" : "var(--border)",
                scale: hoveredKey === k ? 1.15 : 1,
                boxShadow: hoveredKey === k ? "0 0 12px var(--cyan-glow)" : "none"
              }}
              transition={{ type: "spring", stiffness: 400, damping: 22 }}
              style={{
                width: 36, height: 36,
                border: "1px solid var(--border)",
                borderRadius: 6,
                display: "flex", alignItems: "center", justifyContent: "center",
                fontSize: 12, fontWeight: 600, color: "var(--text-primary)",
                fontFamily: "var(--font-mono)",
                cursor: "default",
              }}
            >
              {k}
            </motion.div>
          ))}
        </div>
      ))}
      {/* Space + special keys */}
      <div style={{ display: "flex", gap: 4, justifyContent: "center", marginTop: 4 }}>
        {["BKSP","SPACE","ENTER"].map((k) => (
          <motion.div 
            key={k} 
            animate={{
              background: hoveredKey === k
                ? "linear-gradient(135deg, var(--cyan-dim), var(--violet))"
                : "var(--bg-card)",
              borderColor: hoveredKey === k ? "var(--cyan)" : "var(--border)",
              scale: hoveredKey === k ? 1.05 : 1,
              boxShadow: hoveredKey === k ? "0 0 10px var(--cyan-glow)" : "none"
            }}
            style={{
              width: k === "SPACE" ? 160 : 60, height: 36,
              border: "1px solid var(--border)",
              borderRadius: 6, display: "flex", alignItems: "center", justifyContent: "center",
              fontSize: 10, color: "var(--text-muted)", fontFamily: "var(--font-mono)", fontWeight: 600,
            }}
          >
            {k}
          </motion.div>
        ))}
      </div>
    </div>
  );
}

export default function AirTyping() {
  const { typedText, hoverKey, modules, toggleModule, send } = useStore();
  const [mode, setMode] = useState("qwerty");
  const [dwellMs, setDwellMs] = useState(700);

  const handleModeChange = (newMode) => {
    setMode(newMode);
    send({ type: "update_profile", profile: { typing_mode: newMode } });
  };

  const wpm = Math.round((typedText.split(" ").length / Math.max(1, typedText.length / 5)) * 60 * 5);

  return (
    <motion.div 
      variants={containerVariants}
      initial="hidden"
      animate="show"
      style={{ display: "flex", flexDirection: "column", gap: 16 }}
    >
      <motion.div className="page-header" variants={itemVariants}>
        <h1 style={{ background: "linear-gradient(135deg, #fff, var(--cyan))", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>Air Typing</h1>
        <p>Type without a keyboard using hand gestures and a virtual overlay</p>
      </motion.div>

      {/* Mode selector */}
      <motion.div style={{ display: "flex", gap: 12, marginBottom: 4 }} variants={itemVariants}>
        {MODES.map((m) => (
          <motion.div
            key={m.id}
            className="card"
            style={{ flex: 1, cursor: "pointer", position: "relative" }}
            animate={{
              borderColor: mode === m.id ? "rgba(0,245,255,0.3)" : "var(--border)",
              boxShadow: mode === m.id ? "0 0 15px var(--cyan-glow)" : "var(--shadow-card)"
            }}
            whileHover={{ y: -3, borderColor: "rgba(0,245,255,0.25)" }}
            onClick={() => handleModeChange(m.id)}
          >
            <div style={{ fontSize: 28, marginBottom: 8 }}>{m.icon}</div>
            <div style={{ fontFamily: "var(--font-display)", fontWeight: 600, fontSize: 13, marginBottom: 4 }}>{m.title}</div>
            <p style={{ fontSize: 11, color: "var(--text-muted)" }}>{m.desc}</p>
            {mode === m.id && (
              <motion.div 
                layoutId="activeModeBadge" 
                style={{ marginTop: 10 }}
                transition={{ type: "spring", stiffness: 350, damping: 25 }}
              >
                <span className="badge badge-active">Active</span>
              </motion.div>
            )}
          </motion.div>
        ))}
      </motion.div>

      <div style={{ display: "grid", gridTemplateColumns: "1.5fr 1fr", gap: 16 }}>
        <motion.div style={{ display: "flex", flexDirection: "column", gap: 16 }} variants={itemVariants}>
          {/* Keyboard preview */}
          <div className="card">
            <div className="card__title"><span className="card__title-dot" /> Keyboard Preview</div>
            <KeyboardPreview hoveredKey={hoverKey} />
            <AnimatePresence>
              {hoverKey && (
                <motion.div
                  initial={{ opacity: 0, y: 8 }} 
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0 }}
                  style={{ marginTop: 12, textAlign: "center", fontFamily: "var(--font-mono)", color: "var(--cyan)", fontSize: 13 }}
                >
                  Hovering: <strong>{hoverKey}</strong>
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {/* Typed text display */}
          <div className="card">
            <div className="card__title"><span className="card__title-dot" /> Live Text Buffer</div>
            <div style={{
              minHeight: 80, padding: 14, background: "var(--bg-elevated)", borderRadius: 10,
              border: "1px solid var(--border)", fontFamily: "var(--font-mono)",
              fontSize: 14, color: "var(--text-primary)", lineHeight: 1.6,
              wordBreak: "break-all", position: "relative"
            }}>
              {typedText || <span style={{ color: "var(--text-muted)" }}>Start typing in the air…</span>}
              <motion.span 
                animate={{ opacity: [1, 0, 1] }}
                transition={{ duration: 1.0, repeat: Infinity }}
                style={{ borderLeft: "2px solid var(--cyan)", marginLeft: 2 }} 
              />
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", marginTop: 10 }}>
              <span style={{ fontSize: 11, color: "var(--text-muted)" }}>{typedText.length} chars</span>
              <span style={{ fontSize: 11, color: "var(--cyan)", fontFamily: "var(--font-mono)" }}>{wpm > 0 ? `~${wpm} WPM` : ""}</span>
            </div>
            <button className="btn btn-ghost mt-12" style={{ fontSize: 11 }} onClick={() => send({ type: "clear_text" })}>Clear Buffer</button>
          </div>
        </motion.div>

        <motion.div style={{ display: "flex", flexDirection: "column", gap: 16 }} variants={itemVariants}>
          {/* Controls */}
          <div className="card">
            <div className="card__title"><span className="card__title-dot" /> Settings</div>
            <div className="slider-row">
              <div className="slider-label"><span>Dwell Time</span><span className="slider-value">{dwellMs}ms</span></div>
              <input type="range" min={300} max={1500} step={50} value={dwellMs}
                onChange={(e) => { setDwellMs(+e.target.value); send({ type: "update_profile", profile: { dwell_time_ms: +e.target.value } }); }} />
            </div>
            <div className="toggle-row">
              <div><div className="toggle-label">Air Typing Module</div><div className="toggle-desc">Enable overlay on webcam</div></div>
              <label className="toggle" id="toggle-air-typing" style={{ cursor: "pointer" }}>
                <input type="checkbox" checked={modules.air_typing} onChange={() => toggleModule("air_typing")} />
                <motion.div 
                  className="toggle__track"
                  animate={{
                    background: modules.air_typing 
                      ? "linear-gradient(90deg, var(--cyan-dim), var(--violet))" 
                      : "var(--bg-elevated)",
                    borderColor: modules.air_typing ? "transparent" : "var(--border)",
                    boxShadow: modules.air_typing ? "0 0 12px var(--cyan-glow)" : "none"
                  }}
                  transition={{ duration: 0.2 }}
                />
                <motion.div 
                  className="toggle__thumb"
                  animate={{ x: modules.air_typing ? 18 : 0 }}
                  transition={{ type: "spring", stiffness: 500, damping: 28 }}
                />
              </label>
            </div>
          </div>

          {/* How to use */}
          <div className="card">
            <div className="card__title"><span className="card__title-dot" /> How to Type</div>
            {[
              { step: "1", text: "Enable Air Typing in the toggle above" },
              { step: "2", text: "Look at the keyboard overlay in the camera window" },
              { step: "3", text: "Point your index finger at a key" },
              { step: "4", text: `Hold for ${dwellMs}ms to select the key` },
              { step: "5", text: "Text is injected into the active application" },
            ].map((s) => (
              <div key={s.step} style={{ display: "flex", gap: 10, padding: "8px 0", borderBottom: "1px solid var(--border)" }}>
                <div style={{ width: 20, height: 20, borderRadius: "50%", background: "linear-gradient(135deg,var(--cyan-dim),var(--violet))", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 10, fontWeight: 700, color: "#fff", flexShrink: 0 }}>{s.step}</div>
                <span style={{ fontSize: 12, color: "var(--text-secondary)" }}>{s.text}</span>
              </div>
            ))}
          </div>
        </motion.div>
      </div>
    </motion.div>
  );
}
