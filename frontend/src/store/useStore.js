import { create } from "zustand";

const WS_URL = "ws://localhost:8765";

export const useStore = create((set, get) => ({
  // ── Connection ────────────────────────────────────────────────────────────
  wsConnected: false,
  ws: null,

  startupComplete: false,

  // ── Module states ─────────────────────────────────────────────────────────
  modules: {
    virtual_mouse:   false,
    air_typing:      false,
    voice_assistant: false,
    ml_trainer:      false,
    smart_home:      false,
  },

  // ── Mouse status & Multi-Hand Tracking ────────────────────────────────────
  currentGesture: "NONE",
  cursorPos: [0, 0],
  fps: 0,
  dragging: false,
  fingerStates: [0, 0, 0, 0, 0],
  activeHands: 0,
  handsData: [],

  // ── Typing ────────────────────────────────────────────────────────────────
  typedText: "",
  hoverKey: null,

  // ── Voice ─────────────────────────────────────────────────────────────────
  voiceRunning: false,
  commandHistory: [],
  lastCommand: "",
  lastResponse: "",

  // ── ML ────────────────────────────────────────────────────────────────────
  mlRecording: false,
  mlCurrentLabel: "",
  mlDatasetSize: 0,
  mlClassCounts: {},
  mlModelTrained: false,
  mlAccuracy: 0,
  mlTrainingProgress: 0,
  mlTrainingStatus: "idle",

  // ── Smart Home ────────────────────────────────────────────────────────────
  devices: {},
  smartHomeSimulator: true,

  // ── Profile ───────────────────────────────────────────────────────────────
  profile: null,

  // ── Event log ─────────────────────────────────────────────────────────────
  eventLog: [],

  // ── WebSocket connect ─────────────────────────────────────────────────────
  connect() {
    const existing = get().ws;
    if (existing) { try { existing.close(); } catch (_) {} }

    const ws = new WebSocket(WS_URL);

    ws.onopen = () => {
      set({ wsConnected: true, ws });
      ws.send(JSON.stringify({ type: "get_status" }));
    };

    ws.onclose = () => {
      set({ wsConnected: false, ws: null });
      // Auto-reconnect after 2s
      setTimeout(() => { if (!get().wsConnected) get().connect(); }, 2000);
    };

    ws.onerror = () => {
      set({ wsConnected: false });
    };

    ws.onmessage = (e) => {
      try {
        const msg = JSON.parse(e.data);
        get()._handleMessage(msg);
      } catch (_) {}
    };

    set({ ws });
  },

  // ── Send command ──────────────────────────────────────────────────────────
  send(data) {
    const ws = get().ws;
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(data));
    }
  },

  toggleModule(module) {
    const newVal = !get().modules[module];
    set((s) => ({ modules: { ...s.modules, [module]: newVal } }));
    get().send({ type: "toggle_module", module, enabled: newVal });
  },

  completeStartup() {
    set({ startupComplete: true });
  },

  // ── Message dispatcher ────────────────────────────────────────────────────
  _handleMessage(msg) {
    const { type, ...data } = msg;
    const log = (text, logType = "info") => {
      set((s) => ({
        eventLog: [
          { time: Date.now(), text, logType },
          ...s.eventLog.slice(0, 99),
        ],
      }));
    };

    switch (type) {
      case "mouse_status":
        set({
          currentGesture: data.gesture ?? "NONE",
          cursorPos: data.cursor ?? [0, 0],
          fps: data.fps ?? 0,
          dragging: data.dragging ?? false,
          fingerStates: data.finger_states ?? [0, 0, 0, 0, 0],
          activeHands: data.active_hands ?? 0,
          handsData: data.hands_data ?? [],
        });
        break;

      case "typing_status":
        set({ typedText: data.typed_text ?? "", hoverKey: data.hover_key ?? null });
        break;

      case "voice_command":
        set((s) => ({
          lastCommand: data.text,
          commandHistory: [
            { time: Date.now(), text: data.text, type: "command" },
            ...s.commandHistory.slice(0, 49),
          ],
        }));
        log(`🎤 ${data.text}`, "cmd");
        break;

      case "voice_response":
        set((s) => ({
          lastResponse: data.text,
          commandHistory: [
            { time: Date.now(), text: data.text, type: "response" },
            ...s.commandHistory.slice(0, 49),
          ],
        }));
        log(`🤖 ${data.text}`, "resp");
        break;

      case "voice_status":
        set({ voiceRunning: data.status === "listening" });
        break;

      case "ml_recording":
        set({ mlRecording: data.recording, mlCurrentLabel: data.label });
        break;

      case "ml_status_update":
        set({
          mlDatasetSize: data.dataset_size,
          mlClassCounts: data.class_counts,
          mlModelTrained: data.model_trained,
          mlAccuracy: data.last_accuracy,
          mlRecording: data.recording,
        });
        break;

      case "ml_training":
        set({ mlTrainingProgress: data.progress, mlTrainingStatus: data.status });
        if (data.accuracy !== undefined) {
          set({ mlAccuracy: data.accuracy, mlModelTrained: true });
          log(`✅ Model trained: ${data.accuracy}% accuracy`, "resp");
        }
        break;

      case "smart_home_action":
        if (data.success) {
          set((s) => ({
            devices: { ...s.devices, [data.device_id]: data.new_state },
          }));
          log(`💡 ${data.device_name}: ${data.action}`, "resp");
        }
        break;

      case "smart_home_status":
        set({ devices: data.devices, smartHomeSimulator: data.simulator });
        break;

      case "module_state":
        set({ modules: data.modules });
        break;

      case "full_status":
        set({ modules: data.modules, profile: data.profile });
        break;

      case "camera_error":
        log(`⚠️ Camera: ${data.message}`, "err");
        break;

      case "voice_error":
        log(`⚠️ Voice: ${data.message}`, "err");
        break;

      default:
        break;
    }
  },
}));
