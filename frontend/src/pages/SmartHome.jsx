import React from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useStore } from "../store/useStore";

const DEVICE_ICONS = { light: "💡", fan: "🌀", ac: "❄️", tv: "📺", plug: "🔌" };
const DEVICE_GESTURES = {
  living_room_light: "Open Palm 🖐",
  bedroom_light:     "Pinky Wave 🤙",
};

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

function DeviceCard({ id, device, onToggle, onAction }) {
  const icon = DEVICE_ICONS[device.type] || "📱";
  const isOn = device.state;

  return (
    <motion.div
      layout
      variants={itemVariants}
      className={`device-card ${isOn ? "device-card--on" : ""}`}
      onClick={() => onToggle(id)}
      whileHover={{ y: -3, borderColor: isOn ? "rgba(0, 255, 136, 0.4)" : "rgba(0, 245, 255, 0.25)", boxShadow: isOn ? "0 0 15px rgba(0, 255, 136, 0.1)" : "0 0 12px var(--cyan-glow)" }}
      whileTap={{ scale: 0.98 }}
      transition={{ type: "spring", stiffness: 350, damping: 25 }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
        <motion.div 
          className="device-icon" 
          animate={{
            background: isOn ? "rgba(0,255,136,0.15)" : "var(--bg-elevated)",
            borderColor: isOn ? "rgba(0,255,136,0.3)" : "var(--border)"
          }}
          style={{ border: "1px solid var(--border)" }}
        >
          {icon}
        </motion.div>
        <span className={`badge ${isOn ? "badge-active" : "badge-idle"}`}>{isOn ? "ON" : "OFF"}</span>
      </div>
      <div>
        <div className="device-name">{device.name}</div>
        <div className="device-status">{device.type.toUpperCase()}</div>
      </div>

      {/* Device-specific controls */}
      <AnimatePresence>
        {device.type === "light" && isOn && (
          <motion.div 
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ type: "spring", stiffness: 350, damping: 25 }}
            style={{ overflow: "hidden" }}
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ fontSize: 10, color: "var(--text-muted)", marginBottom: 4, marginTop: 8 }}>BRIGHTNESS</div>
            <input type="range" min={0} max={100} step={5}
              value={device.brightness ?? 80}
              onChange={(e) => onAction(id, "set_brightness", +e.target.value)}
              style={{ width: "100%" }} />
            <div style={{ fontSize: 10, color: "var(--cyan)", textAlign: "right", fontFamily: "var(--font-mono)" }}>{device.brightness}%</div>
          </motion.div>
        )}

        {device.type === "ac" && isOn && (
          <motion.div 
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ type: "spring", stiffness: 350, damping: 25 }}
            style={{ overflow: "hidden" }}
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ fontSize: 10, color: "var(--text-muted)", marginBottom: 4, marginTop: 8 }}>TEMPERATURE</div>
            <div style={{ display: "flex", gap: 6 }}>
              <button className="btn btn-ghost" style={{ fontSize: 12, padding: "3px 8px" }} onClick={() => onAction(id, "set_temp", (device.temp ?? 24) - 1)}>−</button>
              <div style={{ flex: 1, textAlign: "center", fontFamily: "var(--font-mono)", fontSize: 16, color: "var(--cyan)", padding: "3px 0" }}>{device.temp}°C</div>
              <button className="btn btn-ghost" style={{ fontSize: 12, padding: "3px 8px" }} onClick={() => onAction(id, "set_temp", (device.temp ?? 24) + 1)}>+</button>
            </div>
          </motion.div>
        )}

        {device.type === "tv" && isOn && (
          <motion.div 
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ type: "spring", stiffness: 350, damping: 25 }}
            style={{ overflow: "hidden" }}
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ display: "flex", gap: 6, marginTop: 8 }}>
              <button className="btn btn-ghost" style={{ fontSize: 11, padding: "3px 8px", flex: 1 }} onClick={() => onAction(id, "volume_down")}>🔈 Vol−</button>
              <button className="btn btn-ghost" style={{ fontSize: 11, padding: "3px 8px", flex: 1 }} onClick={() => onAction(id, "volume_up")}>🔊 Vol+</button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {DEVICE_GESTURES[id] && (
        <div style={{ fontSize: 10, color: "var(--text-muted)", marginTop: 4 }}>
          Gesture: <span style={{ color: "var(--violet-light)", fontWeight: "500" }}>{DEVICE_GESTURES[id]}</span>
        </div>
      )}
    </motion.div>
  );
}

export default function SmartHome() {
  const { devices, smartHomeSimulator, send } = useStore();

  const handleToggle = (id) => send({ type: "smart_home_action", device_id: id, action: "toggle" });
  const handleAction = (id, action, value) => send({ type: "smart_home_action", device_id: id, action, value });

  const devEntries = Object.entries(devices);
  const onCount = devEntries.filter(([, d]) => d.state).length;

  // Request device list on mount
  React.useEffect(() => {
    send({ type: "smart_home_devices" });
  }, []);

  return (
    <motion.div 
      variants={containerVariants}
      initial="hidden"
      animate="show"
      style={{ display: "flex", flexDirection: "column", gap: 16 }}
    >
      <motion.div className="page-header" variants={itemVariants}>
        <h1 style={{ background: "linear-gradient(135deg, #fff, var(--cyan))", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>Smart Home</h1>
        <p>Gesture-controlled IoT devices — {smartHomeSimulator ? "Simulator Mode" : "Live Mode"}</p>
      </motion.div>

      {/* Stats */}
      <motion.div className="grid-4 mb-4" variants={itemVariants}>
        <motion.div 
          className="stat-tile"
          whileHover={{ y: -3, borderColor: "rgba(0, 245, 255, 0.2)", boxShadow: "0 0 15px var(--cyan-glow)" }}
          transition={{ type: "spring", stiffness: 350, damping: 25 }}
        >
          <div className="stat-tile__label">Total Devices</div>
          <div className="stat-tile__value">{devEntries.length}</div>
          <div className="stat-tile__sub">Registered</div>
        </motion.div>
        
        <motion.div 
          className="stat-tile"
          whileHover={{ y: -3, borderColor: "rgba(0, 255, 136, 0.3)", boxShadow: "0 0 15px rgba(0, 255, 136, 0.1)" }}
          transition={{ type: "spring", stiffness: 350, damping: 25 }}
        >
          <div className="stat-tile__label">Active Devices</div>
          <div className="stat-tile__value" style={{ color: "var(--green)" }}>{onCount}</div>
          <div className="stat-tile__sub">Turned on</div>
        </motion.div>
        
        <motion.div 
          className="stat-tile"
          whileHover={{ y: -3, borderColor: "rgba(124, 58, 237, 0.3)", boxShadow: "0 0 15px var(--violet-glow)" }}
          transition={{ type: "spring", stiffness: 350, damping: 25 }}
        >
          <div className="stat-tile__label">Mode</div>
          <div className="stat-tile__value" style={{ fontSize: 14 }}>
            <span className={`badge ${smartHomeSimulator ? "badge-warning" : "badge-active"}`}>
              {smartHomeSimulator ? "Simulator" : "Live"}
            </span>
          </div>
          <div className="stat-tile__sub">Connection type</div>
        </motion.div>
        
        <motion.div 
          className="stat-tile"
          whileHover={{ y: -3, borderColor: "rgba(0, 245, 255, 0.2)", boxShadow: "0 0 15px var(--cyan-glow)" }}
          transition={{ type: "spring", stiffness: 350, damping: 25 }}
        >
          <div className="stat-tile__label">Gesture Bindings</div>
          <div className="stat-tile__value">{Object.keys(DEVICE_GESTURES).length}</div>
          <div className="stat-tile__sub">Mapped gestures</div>
        </motion.div>
      </motion.div>

      {/* Device grid */}
      <motion.div className="grid-auto" variants={containerVariants}>
        {devEntries.length === 0 ? (
          <motion.div className="card" style={{ gridColumn: "1/-1", textAlign: "center", padding: 40 }} variants={itemVariants}>
            <div style={{ fontSize: 40, marginBottom: 12 }}>🏠</div>
            <p style={{ color: "var(--text-muted)", fontSize: 13 }}>No devices found. Start the Python engine to load devices.</p>
          </motion.div>
        ) : (
          devEntries.map(([id, device]) => (
            <DeviceCard key={id} id={id} device={device} onToggle={handleToggle} onAction={handleAction} />
          ))
        )}
      </motion.div>

      {/* Gesture map */}
      <motion.div className="card" variants={itemVariants}>
        <div className="card__title"><span className="card__title-dot" /> Gesture → Device Bindings</div>
        <div style={{ display: "flex", flexDirection: "column", gap: 0 }}>
          {Object.entries(DEVICE_GESTURES).map(([devId, gesture]) => (
            <div key={devId} className="toggle-row">
              <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
                <span style={{ fontSize: 20 }}>{DEVICE_ICONS[devices[devId]?.type] || "📱"}</span>
                <div>
                  <div className="toggle-label">{devices[devId]?.name || devId}</div>
                  <div className="toggle-desc">Triggers on gesture</div>
                </div>
              </div>
              <div className="gesture-chip">{gesture}</div>
            </div>
          ))}
          <div className="toggle-row" style={{ color: "var(--text-muted)", fontSize: 11, justifyContent: "center", paddingTop: 12 }}>
            More bindings can be added in smart_home.py → GESTURE_DEVICE_MAP
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}
