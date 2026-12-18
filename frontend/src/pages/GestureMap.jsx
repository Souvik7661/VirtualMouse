import React, { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useStore } from "../store/useStore";

const DEFAULT_GESTURES = [
  { key: "01000", label: "Index Only",     icon: "☝️",  action: "CURSOR_MOVE",  desc: "Move the cursor" },
  { key: "01100", label: "Index + Middle", icon: "✌️",  action: "LEFT_CLICK",  desc: "Left mouse click" },
  { key: "01010", label: "Index + Ring",   icon: "🤞",  action: "RIGHT_CLICK", desc: "Right mouse click" },
  { key: "01110", label: "3 Fingers",      icon: "🖖",  action: "DOUBLE_CLICK",desc: "Double click" },
  { key: "00000", label: "Fist",           icon: "✊",  action: "DRAG",        desc: "Click and drag" },
  { key: "10000", label: "Thumb Only",     icon: "👍",  action: "SCROLL",      desc: "Scroll up / down" },
  { key: "11111", label: "Open Palm",      icon: "🖐",  action: "PALM_OPEN",   desc: "Smart home toggle" },
  { key: "00001", label: "Pinky Wave",     icon: "🤙",  action: "PINKY_WAVE",  desc: "Bedroom light" },
];

const ACTIONS = [
  "CURSOR_MOVE","LEFT_CLICK","RIGHT_CLICK","DOUBLE_CLICK",
  "DRAG","SCROLL","PALM_OPEN","PINKY_WAVE","NONE",
];

const containerVariants = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: {
      staggerChildren: 0.04,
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

function GestureCard({ gesture, onRemap }) {
  const [editing, setEditing] = useState(false);
  const [selected, setSelected] = useState(gesture.action);

  const save = () => {
    onRemap(gesture.key, selected);
    setEditing(false);
  };

  return (
    <motion.div
      layout
      variants={itemVariants}
      className="card"
      style={{ cursor: "pointer" }}
      whileHover={{ y: -3, borderColor: "rgba(0,245,255,0.25)", boxShadow: "0 0 12px var(--cyan-glow)" }}
      whileTap={{ scale: 0.98 }}
      onClick={() => !editing && setEditing(true)}
    >
      <div style={{ fontSize: 36, marginBottom: 10 }}>{gesture.icon}</div>
      <div style={{ fontFamily: "var(--font-display)", fontWeight: 600, fontSize: 14, color: "var(--text-primary)", marginBottom: 4 }}>
        {gesture.label}
      </div>
      <div style={{ fontFamily: "var(--font-mono)", fontSize: 10, color: "var(--text-muted)", letterSpacing: 2, marginBottom: 8 }}>
        {gesture.key}
      </div>
      <span className="badge badge-active" style={{ fontSize: 10 }}>{gesture.action}</span>
      <p style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 8 }}>{gesture.desc}</p>

      <AnimatePresence>
        {editing && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ type: "spring", stiffness: 350, damping: 25 }}
            style={{ marginTop: 14, borderTop: "1px solid var(--border)", paddingTop: 12, overflow: "hidden" }}
            onClick={(e) => e.stopPropagation()}
          >
            <p style={{ fontSize: 11, color: "var(--text-secondary)", marginBottom: 8 }}>Remap to action:</p>
            <select
              value={selected}
              onChange={(e) => setSelected(e.target.value)}
              style={{
                width: "100%", padding: "6px 8px", borderRadius: 8,
                background: "var(--bg-elevated)", border: "1px solid var(--border)",
                color: "var(--text-primary)", fontSize: 12, marginBottom: 10,
                outline: "none", cursor: "pointer"
              }}
            >
              {ACTIONS.map((a) => <option key={a} value={a}>{a}</option>)}
            </select>
            <div style={{ display: "flex", gap: 6 }}>
              <button className="btn btn-primary" style={{ flex: 1, padding: "6px" }} onClick={save}>Save</button>
              <button className="btn btn-ghost" style={{ flex: 1, padding: "6px" }} onClick={() => setEditing(false)}>Cancel</button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

/* ── Sensitivity controls ────────────────────────────────────────────────── */
function SensitivityPanel() {
  const { profile, send } = useStore();
  const [cursor, setCursor] = useState(profile?.cursor_sensitivity ?? 1.5);
  const [scroll, setScroll] = useState(profile?.scroll_sensitivity ?? 30);
  const [smooth, setSmooth] = useState(profile?.smoothing ?? 9);
  const [cooldown, setCooldown] = useState(profile?.click_cooldown_ms ?? 140);
  const [maxHands, setMaxHands] = useState(profile?.max_hands ?? 2);

  const save = () => {
    send({ type: "update_profile", profile: { cursor_sensitivity: cursor, scroll_sensitivity: scroll, smoothing: smooth, click_cooldown_ms: cooldown, max_hands: maxHands } });
  };

  return (
    <motion.div className="card" variants={itemVariants} whileHover={{ borderColor: "rgba(124,58,237,0.25)" }}>
      <div className="card__title"><span className="card__title-dot" /> Tracking & Sensitivity Controls</div>
      <div className="slider-row">
        <div className="slider-label"><span>Max Hands Tracked</span><span className="slider-value">{maxHands} Hands</span></div>
        <input type="range" min={1} max={4} step={1} value={maxHands} onChange={(e) => setMaxHands(+e.target.value)} />
      </div>
      <div className="slider-row">
        <div className="slider-label"><span>Cursor Speed</span><span className="slider-value">{cursor.toFixed(1)}×</span></div>
        <input type="range" min={0.5} max={3} step={0.1} value={cursor} onChange={(e) => setCursor(+e.target.value)} />
      </div>
      <div className="slider-row">
        <div className="slider-label"><span>Scroll Speed</span><span className="slider-value">{scroll}</span></div>
        <input type="range" min={5} max={100} step={5} value={scroll} onChange={(e) => setScroll(+e.target.value)} />
      </div>
      <div className="slider-row">
        <div className="slider-label"><span>Smoothing (1-Euro Filter)</span><span className="slider-value">{smooth}</span></div>
        <input type="range" min={1} max={15} step={1} value={smooth} onChange={(e) => setSmooth(+e.target.value)} />
      </div>
      <div className="slider-row">
        <div className="slider-label"><span>Click Cooldown</span><span className="slider-value">{cooldown}ms</span></div>
        <input type="range" min={50} max={1000} step={25} value={cooldown} onChange={(e) => setCooldown(+e.target.value)} />
      </div>
      <button className="btn btn-primary mt-16 w-full" onClick={save}>Save Profile</button>
    </motion.div>
  );
}

/* ── Main ─────────────────────────────────────────────────────────────────── */
export default function GestureMap() {
  const { send } = useStore();
  const [gestures, setGestures] = useState(DEFAULT_GESTURES);

  const handleRemap = (key, newAction) => {
    setGestures((prev) => prev.map((g) => g.key === key ? { ...g, action: newAction } : g));
    const map = Object.fromEntries(gestures.map((g) => [g.key, g.key === key ? newAction : g.action]));
    send({ type: "update_profile", profile: { gesture_map: map } });
  };

  return (
    <motion.div 
      variants={containerVariants}
      initial="hidden"
      animate="show"
      style={{ display: "flex", flexDirection: "column", gap: 16 }}
    >
      <motion.div className="page-header" variants={itemVariants}>
        <h1 style={{ background: "linear-gradient(135deg, #fff, var(--cyan))", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>Gesture Map</h1>
        <p>Customize which gesture triggers which action. Click any card to remap.</p>
      </motion.div>

      <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr", gap: 20 }}>
        <motion.div className="grid-auto" variants={containerVariants}>
          {gestures.map((g) => (
            <GestureCard key={g.key} gesture={g} onRemap={handleRemap} />
          ))}
        </motion.div>

        <motion.div style={{ display: "flex", flexDirection: "column", gap: 16 }} variants={itemVariants}>
          <SensitivityPanel />

          <motion.div className="card" whileHover={{ borderColor: "rgba(0,245,255,0.15)" }}>
            <div className="card__title"><span className="card__title-dot" /> Keyboard Shortcuts</div>
            {[
              { key: "M", desc: "Toggle virtual mouse" },
              { key: "T", desc: "Toggle air typing" },
              { key: "V", desc: "Toggle voice assistant" },
              { key: "Q", desc: "Quit engine" },
            ].map((s) => (
              <div key={s.key} className="toggle-row" style={{ padding: "8px 0" }}>
                <span className="gesture-chip" style={{ padding: "3px 8px", fontSize: 11 }}>{s.key}</span>
                <span style={{ fontSize: 12, color: "var(--text-secondary)" }}>{s.desc}</span>
              </div>
            ))}
          </motion.div>
        </motion.div>
      </div>
    </motion.div>
  );
}
