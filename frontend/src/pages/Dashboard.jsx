import React, { useRef, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useStore } from "../store/useStore";

/* ── Motion Variants ──────────────────────────────────────────────────────── */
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

/* ── Finger-state visualizer ───────────────────────────────────────────────── */
function FingerBar({ states }) {
  const fingers = ["T", "I", "M", "R", "P"];
  return (
    <div style={{ display: "flex", gap: 6, marginTop: 12 }}>
      {fingers.map((f, i) => (
        <div key={f} style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 4 }}>
          <motion.div 
            animate={{
              background: states[i]
                ? "linear-gradient(180deg, var(--cyan), var(--violet))"
                : "var(--bg-elevated)",
              borderColor: states[i] ? "var(--cyan)" : "var(--border)",
              boxShadow: states[i] ? "0 0 12px var(--cyan-glow)" : "none",
              scale: states[i] ? [1, 1.05, 1] : 1
            }}
            transition={{ type: "spring", stiffness: 350, damping: 20 }}
            style={{
              width: 28, height: 48,
              borderRadius: 6,
              border: "1px solid var(--border)",
            }} 
          />
          <span style={{ fontSize: 9, color: states[i] ? "var(--cyan)" : "var(--text-muted)", fontFamily: "var(--font-mono)" }}>{f}</span>
        </div>
      ))}
    </div>
  );
}

/* ── Live SVG Hand Skeleton Visualizer ─────────────────────────────────────── */
const HAND_CONNECTIONS = [
  [0, 1], [1, 2], [2, 3], [3, 4],           // Thumb
  [0, 5], [5, 6], [6, 7], [7, 8],           // Index
  [5, 9], [9, 10], [10, 11], [11, 12],      // Middle
  [9, 13], [13, 14], [14, 15], [15, 16],    // Ring
  [13, 17], [0, 17], [17, 18], [18, 19], [19, 20] // Pinky
];

function HandSkeletonCanvas() {
  const { handsData, activeHands } = useStore();

  return (
    <div style={{ position: "relative", width: "100%", paddingBottom: "56.25%", background: "var(--bg-elevated)", borderRadius: 12, overflow: "hidden", border: "1px solid var(--border)" }}>
      <div style={{ position: "absolute", inset: 0 }}>
        {/* Background Grid */}
        <div style={{ position: "absolute", inset: 0, backgroundImage: "linear-gradient(rgba(0,245,255,0.04) 1px,transparent 1px),linear-gradient(90deg,rgba(0,245,255,0.04) 1px,transparent 1px)", backgroundSize: "20px 20px" }} />

        {activeHands === 0 ? (
          <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 8, color: "var(--text-muted)", fontSize: 13 }}>
            <span style={{ fontSize: 24, opacity: 0.6 }}>🖐</span>
            <span>No hand detected in camera view</span>
          </div>
        ) : (
          <svg style={{ width: "100%", height: "100%", overflow: "visible" }} viewBox="0 0 640 480">
            {handsData.map((hand, hIdx) => {
              const lms = hand.pixel_landmarks || [];
              const isRight = hand.handedness === "Right";
              const strokeColor = isRight ? "var(--cyan)" : "#fbbf24"; // Cyan vs Amber
              const glowColor = isRight ? "rgba(0,245,255,0.4)" : "rgba(251,191,36,0.4)";

              return (
                <g key={`hand-${hIdx}`}>
                  {/* Bone lines */}
                  {HAND_CONNECTIONS.map(([p1, p2], cIdx) => {
                    if (!lms[p1] || !lms[p2]) return null;
                    return (
                      <line
                        key={`conn-${hIdx}-${cIdx}`}
                        x1={lms[p1][0]}
                        y1={lms[p1][1]}
                        x2={lms[p2][0]}
                        y2={lms[p2][1]}
                        stroke={strokeColor}
                        strokeWidth="2.5"
                        strokeLinecap="round"
                        style={{ filter: `drop-shadow(0 0 6px ${glowColor})` }}
                      />
                    );
                  })}

                  {/* Joint nodes */}
                  {lms.map(([x, y], jIdx) => {
                    const isTip = [4, 8, 12, 16, 20].includes(jIdx);
                    return (
                      <circle
                        key={`joint-${hIdx}-${jIdx}`}
                        cx={x}
                        cy={y}
                        r={isTip ? 6 : 3.5}
                        fill={isTip ? "#ec4899" : "#ffffff"}
                        stroke={strokeColor}
                        strokeWidth="1.5"
                        style={{ filter: isTip ? "drop-shadow(0 0 8px #ec4899)" : "none" }}
                      />
                    );
                  })}

                  {/* Hand Label */}
                  {lms[0] && (
                    <g transform={`translate(${lms[0][0] - 30}, ${lms[0][1] + 30})`}>
                      <rect width="70" height="20" rx="4" fill="rgba(10,10,20,0.85)" stroke={strokeColor} strokeWidth="1" />
                      <text x="35" y="13" fill="#ffffff" fontSize="10" fontFamily="var(--font-mono)" textAnchor="middle" fontWeight="bold">
                        {hand.handedness || "Hand"} #{hIdx+1}
                      </text>
                    </g>
                  )}
                </g>
              );
            })}
          </svg>
        )}

        <div style={{ position: "absolute", bottom: 8, right: 10, fontFamily: "var(--font-mono)", fontSize: 10, color: "var(--text-muted)", background: "rgba(0,0,0,0.5)", padding: "2px 6px", borderRadius: 4 }}>
          Detected Hands: {activeHands}
        </div>
      </div>
    </div>
  );
}

/* ── Cursor tracker dot ────────────────────────────────────────────────────── */
function CursorTrail({ pos }) {
  const [sw, sh] = [window.screen.width || 1920, window.screen.height || 1080];
  const px = (pos[0] / sw) * 100;
  const py = (pos[1] / sh) * 100;
  return (
    <div style={{ position: "relative", width: "100%", paddingBottom: "56.25%", background: "var(--bg-elevated)", borderRadius: 12, overflow: "hidden", border: "1px solid var(--border)" }}>
      <div style={{ position: "absolute", inset: 0 }}>
        {/* Grid */}
        <div style={{ position: "absolute", inset: 0, backgroundImage: "linear-gradient(rgba(0,245,255,0.04) 1px,transparent 1px),linear-gradient(90deg,rgba(0,245,255,0.04) 1px,transparent 1px)", backgroundSize: "20px 20px" }} />
        {/* Cursor dot */}
        <motion.div
          animate={{ left: `${px}%`, top: `${py}%` }}
          transition={{ type: "spring", stiffness: 350, damping: 25 }}
          style={{ position: "absolute", width: 12, height: 12, borderRadius: "50%", background: "var(--cyan)", boxShadow: "0 0 16px var(--cyan)", transform: "translate(-50%,-50%)" }}
        />
        {/* Crosshair */}
        <div style={{ position: "absolute", left: `${px}%`, top: 0, bottom: 0, width: 1, background: "rgba(0,245,255,0.1)", transform: "translateX(-50%)" }} />
        <div style={{ position: "absolute", top: `${py}%`, left: 0, right: 0, height: 1, background: "rgba(0,245,255,0.1)", transform: "translateY(-50%)" }} />
        <div style={{ position: "absolute", bottom: 8, right: 10, fontFamily: "var(--font-mono)", fontSize: 10, color: "var(--text-muted)" }}>
          {pos[0]}, {pos[1]}
        </div>
      </div>
    </div>
  );
}

/* ── Module toggle row ─────────────────────────────────────────────────────── */
function ModuleToggle({ id, label, desc, icon }) {
  const { modules, toggleModule } = useStore();
  const active = modules[id];
  return (
    <motion.div 
      className="toggle-row"
      whileHover={{ x: 4 }}
      transition={{ type: "spring", stiffness: 300, damping: 25 }}
    >
      <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
        <span style={{ fontSize: 20 }}>{icon}</span>
        <div>
          <div className="toggle-label">{label}</div>
          <div className="toggle-desc">{desc}</div>
        </div>
      </div>
      <label className="toggle" id={`toggle-${id}`} style={{ cursor: "pointer" }}>
        <input type="checkbox" checked={active} onChange={() => toggleModule(id)} />
        <motion.div 
          className="toggle__track"
          animate={{
            background: active 
              ? "linear-gradient(90deg, var(--cyan-dim), var(--violet))" 
              : "var(--bg-elevated)",
            borderColor: active ? "transparent" : "var(--border)",
            boxShadow: active ? "0 0 12px var(--cyan-glow)" : "none"
          }}
          transition={{ duration: 0.2 }}
        />
        <motion.div 
          className="toggle__thumb"
          animate={{ x: active ? 18 : 0 }}
          transition={{ type: "spring", stiffness: 500, damping: 28 }}
        />
      </label>
    </motion.div>
  );
}

/* ── Event log ─────────────────────────────────────────────────────────────── */
function EventLog() {
  const { eventLog } = useStore();
  const ref = useRef(null);
  
  useEffect(() => { 
    if (ref.current) {
      ref.current.scrollTop = 0; 
    }
  }, [eventLog.length]);

  return (
    <div ref={ref} style={{ maxHeight: 200, overflowY: "auto", position: "relative" }}>
      <div style={{ display: "flex", flexDirection: "column" }}>
        <AnimatePresence initial={false}>
          {eventLog.length === 0 ? (
            <motion.p 
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              style={{ color: "var(--text-muted)", fontSize: 12, padding: "12px 0" }}
            >
              Waiting for events…
            </motion.p>
          ) : (
            eventLog.slice(0, 30).map((e, idx) => (
              <motion.div
                key={e.time + "-" + idx}
                initial={{ opacity: 0, x: -15, height: 0 }}
                animate={{ opacity: 1, x: 0, height: "auto" }}
                exit={{ opacity: 0 }}
                transition={{ type: "spring", stiffness: 350, damping: 25 }}
                className="log-item"
                style={{ overflow: "hidden" }}
              >
                <span className="log-time">{new Date(e.time).toLocaleTimeString("en-US", { hour12: false, hour: "2-digit", minute: "2-digit", second: "2-digit" })}</span>
                <span className={`log-type log-type--${e.logType}`}>{e.logType}</span>
                <span className="log-text">{e.text}</span>
              </motion.div>
            ))
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

/* ── Main Dashboard ────────────────────────────────────────────────────────── */
export default function Dashboard() {
  const { currentGesture, cursorPos, fps, dragging, fingerStates, modules, wsConnected } = useStore();

  const MODULES_META = [
    { id: "virtual_mouse",   label: "Virtual Mouse",   desc: "Cursor, click & scroll via hand gestures", icon: "🖱" },
    { id: "air_typing",      label: "Air Typing",      desc: "QWERTY keyboard overlay — dwell-to-type",   icon: "⌨" },
    { id: "voice_assistant", label: "Voice Assistant", desc: "JARVIS voice commands & TTS responses",      icon: "🎙" },
    { id: "ml_trainer",      label: "ML Training",     desc: "Record & train custom gesture classifier",   icon: "🧠" },
    { id: "smart_home",      label: "Smart Home",      desc: "Gesture-controlled IoT devices",             icon: "🏠" },
  ];

  return (
    <motion.div 
      variants={containerVariants}
      initial="hidden"
      animate="show"
      style={{ display: "flex", flexDirection: "column", gap: 16 }}
    >
      <motion.div className="page-header" variants={itemVariants}>
        <h1 style={{ background: "linear-gradient(135deg, #fff, var(--cyan))", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>Mission Control</h1>
        <p>Live engine status, gesture feed, and module controls</p>
      </motion.div>

      {/* Stat row */}
      <motion.div className="grid-4" variants={itemVariants}>
        <motion.div 
          className="stat-tile"
          whileHover={{ y: -3, borderColor: "rgba(0, 245, 255, 0.2)", boxShadow: "0 0 15px var(--cyan-glow)" }}
          transition={{ type: "spring", stiffness: 350, damping: 25 }}
        >
          <div className="stat-tile__label">Current Gesture</div>
          <div className="stat-tile__value" style={{ fontSize: 18, color: "var(--cyan)", fontFamily: "var(--font-mono)" }}>{currentGesture}</div>
          <div className="stat-tile__sub">Active detection</div>
        </motion.div>
        
        <motion.div 
          className="stat-tile"
          whileHover={{ y: -3, borderColor: "rgba(124, 58, 237, 0.3)", boxShadow: "0 0 15px var(--violet-glow)" }}
          transition={{ type: "spring", stiffness: 350, damping: 25 }}
        >
          <div className="stat-tile__label">Frame Rate</div>
          <div className="stat-tile__value">{fps}<span style={{ fontSize: 16, color: "var(--text-secondary)" }}> fps</span></div>
          <div className="stat-tile__sub">Processing speed</div>
        </motion.div>
        
        <motion.div 
          className="stat-tile"
          whileHover={{ y: -3, borderColor: "rgba(0, 245, 255, 0.2)", boxShadow: "0 0 15px var(--cyan-glow)" }}
          transition={{ type: "spring", stiffness: 350, damping: 25 }}
        >
          <div className="stat-tile__label">Cursor Position</div>
          <div className="stat-tile__value" style={{ fontSize: 16, fontFamily: "var(--font-mono)" }}>{cursorPos[0]}, {cursorPos[1]}</div>
          <div className="stat-tile__sub">Screen pixels</div>
        </motion.div>
        
        <motion.div 
          className="stat-tile"
          whileHover={{ y: -3, borderColor: "rgba(124, 58, 237, 0.3)", boxShadow: "0 0 15px var(--violet-glow)" }}
          transition={{ type: "spring", stiffness: 350, damping: 25 }}
        >
          <div className="stat-tile__label">Drag State</div>
          <div className="stat-tile__value" style={{ fontSize: 18 }}>
            <span className={`badge ${dragging ? "badge-warning" : "badge-idle"}`}>
              {dragging ? "DRAGGING" : "IDLE"}
            </span>
          </div>
          <div className="stat-tile__sub">Mouse button state</div>
        </motion.div>
      </motion.div>

      {/* Live Hand Skeleton & Cursor Tracking Row */}
      <div className="grid-2">
        {/* Real-time Hand Skeleton */}
        <motion.div className="card" variants={itemVariants} whileHover={{ borderColor: "rgba(0,245,255,0.25)" }}>
          <div className="card__title"><span className="card__title-dot" /> 2D Hand Skeleton Tracking</div>
          <HandSkeletonCanvas />
        </motion.div>

        {/* Cursor Tracker */}
        <motion.div className="card" variants={itemVariants} whileHover={{ borderColor: "rgba(124,58,237,0.25)" }}>
          <div className="card__title"><span className="card__title-dot" /> Cursor Tracker</div>
          <CursorTrail pos={cursorPos} />
        </motion.div>
      </div>

        {/* Finger states */}
        <motion.div className="card" variants={itemVariants} whileHover={{ borderColor: "rgba(124,58,237,0.2)" }}>
          <div className="card__title"><span className="card__title-dot" /> Hand State</div>
          <div>
            <p style={{ fontSize: 12, color: "var(--text-muted)" }}>Finger extension map (real-time)</p>
            <FingerBar states={fingerStates} />
          </div>

          <div style={{ marginTop: 20 }}>
            <div className="card__title"><span className="card__title-dot" /> Engine Status</div>
            <div style={{ display: "flex", flexDirection: "column", gap: 8, marginTop: 8 }}>
              {[
                { label: "WebSocket", ok: wsConnected },
                { label: "Virtual Mouse", ok: modules.virtual_mouse },
                { label: "Air Typing", ok: modules.air_typing },
                { label: "Voice", ok: modules.voice_assistant },
              ].map((s) => (
                <div key={s.label} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span style={{ fontSize: 12, color: "var(--text-secondary)" }}>{s.label}</span>
                  <span className={`badge ${s.ok ? "badge-active" : "badge-idle"}`}>{s.ok ? "ON" : "OFF"}</span>
                </div>
              ))}
            </div>
          </div>
        </motion.div>

      {/* Module toggles */}
      <motion.div className="card" variants={itemVariants}>
        <div className="card__title"><span className="card__title-dot" /> Module Controls</div>
        {MODULES_META.map((m) => (
          <ModuleToggle key={m.id} {...m} />
        ))}
      </motion.div>

      {/* Event log */}
      <motion.div className="card" variants={itemVariants}>
        <div className="card__title"><span className="card__title-dot" /> Live Event Log</div>
        <EventLog />
      </motion.div>
    </motion.div>
  );
}
