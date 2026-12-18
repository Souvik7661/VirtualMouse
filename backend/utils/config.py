"""
config.py — Global configuration and user settings for the AI Virtual Mouse Ecosystem.
All tuneable parameters live here so modules stay decoupled.
"""

import json
import os

# ─── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
PROFILES_DIR = os.path.join(DATA_DIR, "profiles")
MODELS_DIR = os.path.join(DATA_DIR, "models")
DEFAULT_PROFILE_PATH = os.path.join(PROFILES_DIR, "default.json")

# ─── Camera ───────────────────────────────────────────────────────────────────
CAMERA_INDEX = 0
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
CAMERA_FLIP = True          # Mirror the camera for natural feel

# ─── MediaPipe ────────────────────────────────────────────────────────────────
MAX_HANDS = 2
DETECTION_CONFIDENCE = 0.75
TRACKING_CONFIDENCE = 0.75

# ─── Virtual Mouse ────────────────────────────────────────────────────────────
SMOOTHING_FACTOR = 9
CURSOR_SENSITIVITY = 1.2
CLICK_COOLDOWN_MS = 140
SCROLL_SENSITIVITY = 14
PINCH_RATIO_THRESHOLD = 0.35   # Normalized relative to palm scale
DRAG_PINCH_THRESHOLD = 0.04
DOUBLE_CLICK_INTERVAL = 0.30

# ─── 1-Euro Filter Default Tuning ─────────────────────────────────────────────
ONE_EURO_MIN_CUTOFF = 1.0       # Hz: lower = less jitter when static
ONE_EURO_BETA = 0.007           # speed coefficient: higher = faster response when moving
ONE_EURO_D_CUTOFF = 1.0         # Hz: cutoff for derivative
# ─── Air Typing ───────────────────────────────────────────────────────────────
KEYBOARD_SCALE = 1.0        # Scale of the virtual keyboard overlay
DWELL_TIME_MS = 700         # Time finger must hover over key to select
KEY_HIGHLIGHT_COLOR = (0, 255, 150)
KEY_IDLE_COLOR = (80, 80, 120)
KEY_TEXT_COLOR = (255, 255, 255)
TYPING_MODE = "qwerty"      # "qwerty" | "gesture" | "predictive"

# ─── Voice Assistant ──────────────────────────────────────────────────────────
VOICE_ENERGY_THRESHOLD = 300    # Ambient noise threshold
VOICE_TIMEOUT_SEC = 5           # Seconds to wait for phrase
VOICE_LANGUAGE = "en-US"
VOICE_TTS_RATE = 185            # Words per minute for TTS
VOICE_TTS_VOLUME = 0.9
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")  # Optional for GPT intent

# ─── ML Trainer ───────────────────────────────────────────────────────────────
ML_DATASET_PATH = os.path.join(DATA_DIR, "gesture_dataset.csv")
ML_MODEL_PATH = os.path.join(MODELS_DIR, "gesture_model.pkl")
ML_MIN_SAMPLES = 50         # Minimum samples per class to train
ML_TEST_SPLIT = 0.2

# ─── Smart Home ───────────────────────────────────────────────────────────────
SMART_HOME_SIMULATOR = True     # Use simulator if no real devices
MQTT_BROKER = "localhost"
MQTT_PORT = 1883
HUE_BRIDGE_IP = ""              # Philips Hue bridge IP (if available)
HUE_API_KEY = ""

# ─── WebSocket Server ─────────────────────────────────────────────────────────
WS_HOST = "localhost"
WS_PORT = 8765

GESTURE_MAP = {
    "01000": "CURSOR_MOVE",          # 1 Finger (Index) -> Move
    "01100": "TWO_FINGER_ACTION",    # 2 Fingers (Index + Middle) -> Scroll / Zoom
    "01110": "DRAG",                 # 3 Fingers (Index + Middle + Ring) -> Drag
    "01111": "MULTI_FINGER_ACTION",  # 4 Fingers -> System Actions
    "11111": "MULTI_FINGER_ACTION",  # 5 Fingers -> System Actions
    "00000": "LEFT_CLICK",           # Fist -> Left Click fallback
}

# ─── Profile I/O ──────────────────────────────────────────────────────────────
def load_profile(path: str = DEFAULT_PROFILE_PATH) -> dict:
    """Load user profile JSON, creating default if absent."""
    os.makedirs(PROFILES_DIR, exist_ok=True)
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    default = {
        "name": "Default",
        "cursor_sensitivity": CURSOR_SENSITIVITY,
        "smoothing": SMOOTHING_FACTOR,
        "click_cooldown_ms": CLICK_COOLDOWN_MS,
        "scroll_sensitivity": SCROLL_SENSITIVITY,
        "typing_mode": TYPING_MODE,
        "gesture_map": GESTURE_MAP,
        "voice_enabled": True,
        "modules": {
            "virtual_mouse": True,
            "air_typing": False,
            "voice_assistant": True,
            "ml_trainer": False,
            "smart_home": False,
        }
    }
    save_profile(default, path)
    return default


def save_profile(profile: dict, path: str = DEFAULT_PROFILE_PATH) -> None:
    """Persist profile to disk."""
    os.makedirs(PROFILES_DIR, exist_ok=True)
    with open(path, "w") as f:
        json.dump(profile, f, indent=2)
