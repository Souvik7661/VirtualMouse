import React, { useState } from "react";
import { motion } from "framer-motion";
import { useStore } from "../store/useStore";
import { useNavigate } from "react-router-dom";

const CHOICES = [
  { id: "virtual_mouse",   icon: "🖱", title: "Virtual Mouse",   desc: "Control your cursor and clicks with hand gestures." },
  { id: "air_typing",      icon: "⌨", title: "Air Typing",      desc: "Type on a virtual keyboard in the air using your index finger." },
  { id: "voice_assistant", icon: "🎙", title: "Voice Assistant", desc: "Interact with JARVIS using natural language commands." }
];

export default function StartupScreen() {
  const { wsConnected, send, completeStartup } = useStore();
  const navigate = useNavigate();

  const [selected, setSelected] = useState({
    virtual_mouse: false,
    air_typing: false,
    voice_assistant: false
  });

  const toggleChoice = (id) => {
    setSelected((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const handleStart = () => {
    // Send individual toggle commands for selected modules
    Object.keys(selected).forEach((key) => {
      if (selected[key]) {
        send({ type: "toggle_module", module: key, enabled: true });
      }
    });
    
    // Mark startup as complete to show the normal layout and navigate to dashboard
    completeStartup();
    navigate("/");
  };

  const hasSelection = Object.values(selected).some(v => v);

  return (
    <div style={{
      width: "100%",
      height: "100%",
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      justifyContent: "center",
      position: "relative",
      padding: "40px"
    }}>
      
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, ease: "easeOut" }}
        style={{ textAlign: "center", marginBottom: 60 }}
      >
        <div className="titlebar__logo glow-pulse" style={{ width: 64, height: 64, fontSize: 32, margin: "0 auto 24px" }}>J</div>
        <h1 style={{ fontFamily: "var(--font-display)", fontSize: 48, fontWeight: 800, background: "linear-gradient(135deg, #fff, var(--cyan))", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent", marginBottom: 12 }}>
          Welcome to JARVIS AI
        </h1>
        <p style={{ color: "var(--text-secondary)", fontSize: 16, maxWidth: 500, margin: "0 auto" }}>
          Select the interaction modes you want to activate. You can always change this later in the dashboard.
        </p>
      </motion.div>

      <div style={{ display: "flex", gap: 24, justifyContent: "center", maxWidth: 900, width: "100%" }}>
        {CHOICES.map((choice, i) => (
          <motion.div
            key={choice.id}
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: i * 0.15 }}
            className={`card ${selected[choice.id] ? "card--glow" : ""}`}
            style={{
              flex: 1,
              cursor: "pointer",
              border: selected[choice.id] ? "2px solid var(--cyan)" : "1px solid var(--border)",
              transform: selected[choice.id] ? "translateY(-8px)" : "translateY(0px)",
              transition: "transform 250ms var(--ease), border 250ms var(--ease)"
            }}
            onClick={() => toggleChoice(choice.id)}
            whileHover={{ y: selected[choice.id] ? -8 : -4 }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 16 }}>
              <div style={{ fontSize: 42 }}>{choice.icon}</div>
              <div style={{ 
                width: 24, height: 24, borderRadius: "50%", 
                border: selected[choice.id] ? "none" : "2px solid var(--border)",
                background: selected[choice.id] ? "var(--cyan)" : "transparent",
                display: "flex", alignItems: "center", justifyContent: "center"
              }}>
                {selected[choice.id] && <span style={{ color: "#000", fontSize: 14, fontWeight: "bold" }}>✓</span>}
              </div>
            </div>
            <h2 style={{ fontFamily: "var(--font-display)", fontSize: 20, fontWeight: 700, marginBottom: 8, color: selected[choice.id] ? "var(--cyan)" : "var(--text-primary)" }}>
              {choice.title}
            </h2>
            <p style={{ color: "var(--text-muted)", fontSize: 13, lineHeight: 1.5 }}>
              {choice.desc}
            </p>
          </motion.div>
        ))}
      </div>

      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.8 }}
        style={{ marginTop: 60, display: "flex", flexDirection: "column", alignItems: "center", gap: 16 }}
      >
        <button
          className={`btn ${hasSelection ? "btn-primary" : "btn-ghost"}`}
          style={{ padding: "16px 48px", fontSize: 18, borderRadius: 99, opacity: wsConnected ? 1 : 0.5 }}
          onClick={handleStart}
          disabled={!wsConnected}
        >
          {wsConnected ? (hasSelection ? "Start JARVIS" : "Start Dashboard Only") : "Waiting for Engine..."}
        </button>
        
        {!wsConnected && (
          <div className="ws-badge ws-badge--disconnected">
            <span className="ws-dot" /> Engine Offline — Start python main.py
          </div>
        )}
      </motion.div>
    </div>
  );
}
