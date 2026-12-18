# JARVIS AI — Virtual Mouse + Gesture Ecosystem

<div align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-blue?style=for-the-badge&logo=python" />
  <img src="https://img.shields.io/badge/MediaPipe-0.10-green?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Electron-31-blueviolet?style=for-the-badge&logo=electron" />
  <img src="https://img.shields.io/badge/React-18-61dafb?style=for-the-badge&logo=react" />
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge" />
</div>

---

> **Transform your webcam into a complete human-computer interaction system.**  
> Control your PC with hand gestures, type in the air, issue voice commands, and manage smart home devices — no mouse or keyboard required.

---

## ✨ Features

| Module | Description |
|--------|-------------|
| 🖱 **Virtual Mouse** | Move cursor, left/right click, double-click, drag, scroll |
| ⌨ **Air Typing** | Dwell-time QWERTY keyboard overlay on webcam feed |
| 🎙 **Voice JARVIS** | 15+ voice commands: open apps, search, volume, screenshot |
| 🧠 **ML Training** | Record custom gestures → train RandomForest classifier |
| 🏠 **Smart Home** | Gesture-controlled lights, fan, AC, TV (+ Philips Hue support) |
| ⬡ **Dashboard** | Electron + React control panel with real-time gesture feed |

---

## 🏗 Architecture

```
Webcam + Microphone
        ↓
  OpenCV capture loop
        ↓
  MediaPipe (21 hand landmarks)
        ↓
  Gesture Detector (finger states)
        ↓
  ┌─────────────────────────────────┐
  │  Module Router (main.py)        │
  │  A: Virtual Mouse               │
  │  B: Air Typing                  │
  │  C: Voice Assistant (thread)    │
  │  D: ML Trainer                  │
  │  E: Smart Home                  │
  └─────────────────────────────────┘
        ↓ WebSocket (port 8765)
  Electron + React Dashboard
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- macOS (primary support; Linux works; Windows needs minor tweaks)
- A webcam
- Microphone (for voice commands)

---

### Step 1 — Backend Setup

```bash
cd backend
pip3 install -r requirements.txt
```

> **macOS permissions required:**
> - Camera: System Settings → Privacy → Camera → allow Terminal
> - Microphone: System Settings → Privacy → Microphone → allow Terminal  
> - Accessibility: System Settings → Privacy → Accessibility → allow Terminal (for mouse control)

---

### Step 2 — Start the Engine

```bash
cd backend
python3 main.py
```

An OpenCV window titled **"JARVIS — AI Virtual Mouse"** will open.

**Keyboard shortcuts in the camera window:**

| Key | Action |
|-----|--------|
| `M` | Toggle virtual mouse |
| `T` | Toggle air typing overlay |
| `V` | Toggle voice assistant |
| `Q` | Quit |

---

### Step 3 — Launch the Dashboard

```bash
cd frontend
npm install
npm run dev        # Vite dev server + Electron
```

The JARVIS dashboard will open as a sleek dark-mode Electron app.

---

## 🖐 Gesture Reference

| Finger State | Gesture | Action |
|---|---|---|
| `01000` — Index only | ☝️ Point | Move cursor |
| `01100` — Index + Middle | ✌️ | Left click |
| `01010` — Index + Ring | 🤞 | Right click |
| `01110` — 3 fingers | 🖖 | Double click |
| `00000` — Fist | ✊ | Drag |
| `10000` — Thumb | 👍 | Scroll |
| `11111` — Open palm | 🖐 | Smart home toggle |
| `00001` — Pinky | 🤙 | Bedroom light |

> **Finger encoding:** `[thumb, index, middle, ring, pinky]` — `1` = extended

---

## 🎙 Voice Commands

| Command | Action |
|---|---|
| `"Open Chrome"` | Opens Google Chrome |
| `"Open Finder"` | Opens macOS Finder |
| `"Search for [query]"` | Google search |
| `"Search on YouTube [query]"` | YouTube search |
| `"Volume up / down"` | macOS volume control |
| `"Take a screenshot"` | Saves to Desktop |
| `"Close window"` | Cmd+W |
| `"Switch window"` | Cmd+Tab |
| `"Scroll up / down"` | Page scroll |
| `"Lock screen"` | Sleep display |
| `"What time is it"` | Speaks current time |
| `"What's today's date"` | Speaks current date |
| `"Hello JARVIS"` | Greeting |
| `"Help"` | Lists capabilities |

---

## 🧠 ML Training Workflow

1. Open the **ML Training** tab in the dashboard
2. Type a gesture label (e.g. `thumbs_up`)
3. Click **Start Recording** — hold the gesture in front of camera
4. Click **Stop Recording** — samples saved to `backend/data/gesture_dataset.csv`
5. Repeat for each gesture class (aim for 100+ samples each)
6. Click **Train Classifier** — RandomForest trains in background
7. Model saved to `backend/data/models/gesture_model.pkl`

---

## 🏠 Smart Home Setup

### Simulator Mode (default)
Works out of the box — virtual devices respond to gestures.

### Philips Hue (real devices)
Set environment variables:
```bash
export HUE_BRIDGE_IP="192.168.1.x"
export HUE_API_KEY="your-api-key"
```

Then set `SMART_HOME_SIMULATOR = False` in `backend/utils/config.py`.

### Custom Device Bindings
Edit `GESTURE_DEVICE_MAP` in `backend/modules/smart_home.py`:
```python
GESTURE_DEVICE_MAP = {
    "PALM_OPEN":  ("living_room_light", "toggle"),
    "PINKY_WAVE": ("bedroom_light",     "toggle"),
    # Add your own:
    "01110":      ("tv",                "on"),
}
```

---

## 📁 Project Structure

```
virtualmouse/
├── backend/
│   ├── main.py                 # Engine entry point + WebSocket server
│   ├── requirements.txt
│   ├── utils/
│   │   ├── config.py           # All tunable parameters
│   │   ├── hand_tracker.py     # MediaPipe wrapper
│   │   ├── gesture_detector.py # Landmark → gesture classification
│   │   └── action_engine.py    # OS mouse/keyboard actions
│   ├── modules/
│   │   ├── virtual_mouse.py    # Module A
│   │   ├── air_typing.py       # Module B
│   │   ├── voice_assistant.py  # Module C
│   │   ├── ml_trainer.py       # Module D
│   │   └── smart_home.py       # Module E
│   └── data/
│       ├── profiles/           # User settings JSON
│       └── models/             # Trained ML models
│
├── frontend/
│   ├── electron.js             # Electron main process
│   ├── preload.js              # IPC bridge
│   ├── vite.config.js
│   ├── package.json
│   └── src/
│       ├── App.jsx             # Router + layout
│       ├── store/useStore.js   # Zustand + WebSocket state
│       ├── styles/index.css    # Design system
│       └── pages/
│           ├── Dashboard.jsx
│           ├── GestureMap.jsx
│           ├── AirTyping.jsx
│           ├── VoiceAssist.jsx
│           ├── MLTraining.jsx
│           └── SmartHome.jsx
│
└── README.md
```

---

## ⚙️ Configuration

All parameters are in `backend/utils/config.py`:

| Parameter | Default | Description |
|---|---|---|
| `CURSOR_SENSITIVITY` | `1.5` | Mouse speed multiplier |
| `SMOOTHING_FACTOR` | `5` | Rolling average frames |
| `CLICK_COOLDOWN_MS` | `400` | Min ms between clicks |
| `SCROLL_SENSITIVITY` | `30` | Scroll step size |
| `DWELL_TIME_MS` | `700` | Air typing dwell time |
| `DETECTION_CONFIDENCE` | `0.75` | MediaPipe threshold |
| `WS_PORT` | `8765` | WebSocket server port |

---

## 🎯 Performance Targets

| Metric | Target | Notes |
|---|---|---|
| Gesture accuracy | >97% | With ML model trained |
| Click latency | <50ms | On modern hardware |
| FPS | 25-30 | Depends on CPU/GPU |
| Voice accuracy | >95% | Google STT |
| Air typing WPM | 25-40 | With practice |

---

## 🔮 Future Roadmap

- [ ] Eye tracking cursor mode
- [ ] Facial expression commands
- [ ] TensorFlow deep learning gesture model
- [ ] Emotion-aware interaction
- [ ] AR glasses support
- [ ] Mobile companion app
- [ ] MQTT / Google Nest integration
- [ ] Multi-user profiles

---

## 🛠 Troubleshooting

**Camera not opening**
```bash
# Check camera permissions in System Settings → Privacy → Camera
# Try changing CAMERA_INDEX = 1 in config.py if multiple cameras
```

**PyAutoGUI mouse not moving**
```bash
# Grant Accessibility permissions:
# System Settings → Privacy → Accessibility → add Terminal
```

**Voice not working**
```bash
pip3 install pyaudio
# If pyaudio fails on macOS:
brew install portaudio
pip3 install pyaudio
```

**WebSocket not connecting**
```bash
# Make sure backend is running first: python3 main.py
# Check firewall isn't blocking port 8765
```

---

## 📄 License

MIT © Souvik Kundu 2026
