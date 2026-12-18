import React, { useEffect } from "react";
import { BrowserRouter, Routes, Route, NavLink } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { useStore } from "./store/useStore";

import Dashboard    from "./pages/Dashboard";
import GestureMap   from "./pages/GestureMap";
import AirTyping    from "./pages/AirTyping";
import VoiceAssist  from "./pages/VoiceAssist";
import MLTraining   from "./pages/MLTraining";
import SmartHome    from "./pages/SmartHome";
import StartupScreen from "./pages/StartupScreen";

const NAV = [
  { path: "/",          icon: "⬡",  label: "Dashboard"    },
  { path: "/gestures",  icon: "🖐",  label: "Gesture Map"  },
  { path: "/typing",    icon: "⌨",   label: "Air Typing"   },
  { path: "/voice",     icon: "🎙",  label: "Voice JARVIS" },
  { path: "/ml",        icon: "🧠",  label: "ML Training"  },
  { path: "/smarthome", icon: "🏠",  label: "Smart Home"   },
];

export default function App() {
  const { wsConnected, connect, startupComplete } = useStore();

  useEffect(() => { connect(); }, []);

  if (!startupComplete) {
    return (
      <BrowserRouter>
        <StartupScreen />
      </BrowserRouter>
    );
  }

  return (
    <BrowserRouter>
      <div className="app-shell">
        {/* Sidebar */}
        <aside className="sidebar">
          <div style={{ padding: "4px 8px 20px", borderBottom: "1px solid var(--border)", marginBottom: 8 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <div className="titlebar__logo glow-pulse">J</div>
              <div>
                <div style={{ fontFamily: "var(--font-display)", fontWeight: 700, fontSize: 14, background: "linear-gradient(90deg,var(--cyan),var(--violet-light))", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>
                  JARVIS AI
                </div>
                <div style={{ fontSize: 10, color: "var(--text-muted)" }}>Gesture Ecosystem v2.0</div>
              </div>
            </div>
          </div>

          <div className="sidebar__section-label">Navigation</div>

          {NAV.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === "/"}
              className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
              style={{ position: "relative" }}
            >
              {({ isActive }) => (
                <>
                  {isActive && (
                    <motion.div
                      layoutId="activeTabPill"
                      style={{
                        position: "absolute",
                        inset: 0,
                        borderRadius: "var(--radius-md)",
                        background: "linear-gradient(135deg, rgba(0, 245, 255, 0.08), rgba(124, 58, 237, 0.08))",
                        border: "1px solid rgba(0, 245, 255, 0.2)",
                        zIndex: 0,
                        boxShadow: "0 0 15px rgba(0, 245, 255, 0.05)",
                      }}
                      transition={{ type: "spring", stiffness: 380, damping: 30 }}
                    />
                  )}
                  {isActive && (
                    <motion.div
                      layoutId="activeTabLine"
                      style={{
                        position: "absolute",
                        left: 0,
                        top: "20%",
                        bottom: "20%",
                        width: 2,
                        borderRadius: 99,
                        background: "var(--cyan)",
                        boxShadow: "0 0 8px var(--cyan)",
                        zIndex: 1,
                      }}
                      transition={{ type: "spring", stiffness: 380, damping: 30 }}
                    />
                  )}
                  <span className="nav-icon" style={{ zIndex: 1, position: "relative" }}>{item.icon}</span>
                  <span style={{ zIndex: 1, position: "relative" }}>{item.label}</span>
                </>
              )}
            </NavLink>
          ))}

          {/* Connection status at bottom */}
          <div style={{ marginTop: "auto", paddingTop: 16 }}>
            <div
              className={`ws-badge ${wsConnected ? "ws-badge--connected" : "ws-badge--disconnected"}`}
              style={{ justifyContent: "center" }}
            >
              <span className="ws-dot" />
              {wsConnected ? "Engine Connected" : "Engine Offline"}
            </div>
            <p style={{ fontSize: 10, color: "var(--text-muted)", textAlign: "center", marginTop: 6 }}>
              ws://localhost:8765
            </p>
          </div>
        </aside>

        {/* Main area */}
        <div className="main-content">
          {/* Titlebar */}
          <header className="titlebar">
            <div className="titlebar__brand">
              <span style={{ fontSize: 12, color: "var(--text-muted)", fontFamily: "var(--font-mono)" }}>
                AI Virtual Mouse Ecosystem
              </span>
            </div>
            <div className="titlebar__controls">
              <div className={`ws-badge ${wsConnected ? "ws-badge--connected" : "ws-badge--disconnected"}`}>
                <span className="ws-dot" />
                {wsConnected ? "Live" : "Offline"}
              </div>
            </div>
          </header>

          {/* Pages */}
          <main className="page-area">
            <AnimatePresence mode="wait">
              <Routes>
                <Route path="/"          element={<PageWrapper><Dashboard  /></PageWrapper>} />
                <Route path="/gestures"  element={<PageWrapper><GestureMap /></PageWrapper>} />
                <Route path="/typing"    element={<PageWrapper><AirTyping  /></PageWrapper>} />
                <Route path="/voice"     element={<PageWrapper><VoiceAssist/></PageWrapper>} />
                <Route path="/ml"        element={<PageWrapper><MLTraining /></PageWrapper>} />
                <Route path="/smarthome" element={<PageWrapper><SmartHome  /></PageWrapper>} />
              </Routes>
            </AnimatePresence>
          </main>
        </div>
      </div>
    </BrowserRouter>
  );
}

function PageWrapper({ children }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -8 }}
      transition={{ duration: 0.25, ease: [0.4, 0, 0.2, 1] }}
    >
      {children}
    </motion.div>
  );
}
