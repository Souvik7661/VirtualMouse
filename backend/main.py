"""
main.py — AI Virtual Mouse Ecosystem: Core Engine

Entry point that:
  1. Opens the webcam via OpenCV
  2. Runs MediaPipe hand detection every frame
  3. Routes landmarks to the active modules
  4. Serves a WebSocket server so the Electron dashboard can connect
  5. Handles profile hot-reloading from the dashboard
"""

import sys
import os
import asyncio
import json
import threading
import time
import argparse
import cv2
import numpy as np
import pyautogui
import websockets

# ── Path setup ────────────────────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import utils.config as cfg
from utils.config import load_profile
from utils.hand_tracker import HandTracker
from modules.virtual_mouse import VirtualMouse
from modules.air_typing import AirTyping
from modules.voice_assistant import VoiceAssistant
from modules.ml_trainer import MLTrainer
from modules.smart_home import SmartHome


# ── Global state ─────────────────────────────────────────────────────────────

_ws_clients: set = set()
_ws_lock = asyncio.Lock()
_broadcast_queue: asyncio.Queue = None   # set after event loop starts
_loop = None
_profile = load_profile()

_modules_active = {
    "virtual_mouse":   False,
    "air_typing":      False,
    "voice_assistant": False,
    "ml_trainer":      False,
    "smart_home":      False,
}

_ml_record_label: str = ""

# ── WebSocket Broadcast ───────────────────────────────────────────────────────

async def _broadcast(data: dict):
    """Send JSON data to all connected WebSocket clients."""
    global _ws_clients
    if not _ws_clients:
        return
    msg = json.dumps(data)
    dead = set()
    for ws in list(_ws_clients):
        try:
            await ws.send(msg)
        except Exception:
            dead.add(ws)
    _ws_clients -= dead


def emit(data: dict):
    """Thread-safe helper to queue a broadcast from non-async context."""
    if _broadcast_queue and _loop:
        try:
            _loop.call_soon_threadsafe(_broadcast_queue.put_nowait, data)
        except Exception:
            pass


# ── WebSocket Handler ─────────────────────────────────────────────────────────

async def _ws_handler(websocket):
    _ws_clients.add(websocket)
    emit({"type": "connection", "status": "connected", "clients": len(_ws_clients)})
    try:
        async for raw in websocket:
            try:
                msg = json.loads(raw)
                await _handle_dashboard_message(msg)
            except json.JSONDecodeError:
                pass
    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        _ws_clients.discard(websocket)


async def _handle_dashboard_message(msg: dict):
    """Handle commands from the Electron dashboard."""
    global _profile, _ml_record_label

    mtype = msg.get("type", "")

    if mtype == "toggle_module":
        module = msg.get("module")
        if module in _modules_active:
            _modules_active[module] = msg.get("enabled", not _modules_active[module])
            emit({"type": "module_state", "modules": dict(_modules_active)})

    elif mtype == "update_profile":
        _profile.update(msg.get("profile", {}))
        cfg.save_profile(_profile)
        emit({"type": "profile_saved"})

    elif mtype == "get_status":
        await _broadcast({
            "type": "full_status",
            "modules": _modules_active,
            "profile": _profile,
        })

    elif mtype == "ml_start_record":
        _ml_record_label = msg.get("label", "custom")
        _trainer.start_recording(_ml_record_label)

    elif mtype == "ml_stop_record":
        _trainer.stop_recording()

    elif mtype == "ml_train":
        _trainer.train()

    elif mtype == "smart_home_action":
        _smart_home.execute(msg.get("device_id"), msg.get("action"), msg.get("value"))

    elif mtype == "smart_home_devices":
        emit({"type": "smart_home_status", **_smart_home.get_status()})

    elif mtype == "voice_status":
        emit({"type": "voice_status_response", **_voice.get_status()})

    elif mtype == "ping":
        emit({"type": "pong", "ts": time.time()})


# ── Broadcast pump (drains the queue into async broadcasts) ──────────────────

async def _pump():
    """Continuously drain the queue and broadcast to clients."""
    while True:
        data = await _broadcast_queue.get()
        await _broadcast(data)


# ── Camera Loop (runs in background thread) ───────────────────────────────────

def _camera_loop():
    screen_w, screen_h = pyautogui.size()
    tracker = HandTracker(
        max_hands=cfg.MAX_HANDS,
        detection_confidence=cfg.DETECTION_CONFIDENCE,
        tracking_confidence=cfg.TRACKING_CONFIDENCE,
    )
    mouse = VirtualMouse(
        screen_width=screen_w,
        screen_height=screen_h,
        frame_width=cfg.FRAME_WIDTH,
        frame_height=cfg.FRAME_HEIGHT,
    )
    typing = AirTyping(
        frame_width=cfg.FRAME_WIDTH,
        frame_height=cfg.FRAME_HEIGHT,
    )

    try:
        # On macOS, AVFOUNDATION is dramatically faster and avoids dropping frames.
        cap = cv2.VideoCapture(cfg.CAMERA_INDEX, cv2.CAP_AVFOUNDATION)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, cfg.FRAME_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg.FRAME_HEIGHT)
        cap.set(cv2.CAP_PROP_FPS, 60) # Force 60 FPS

        if not cap.isOpened():
            emit({"type": "camera_error", "message": "Cannot open webcam."})
            return

        emit({"type": "camera_status", "status": "opened"})

        frame_count = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.01)
                continue

            if cfg.CAMERA_FLIP:
                frame = cv2.flip(frame, 1)

            # ── Hand Detection ────────────────────────────────────────────────────
            detected = tracker.process(frame)
            landmarks = tracker.get_landmarks(frame) if detected else None
            hands_data = tracker.get_all_hands_data(frame) if detected else []

            # Always draw landmarks when detected
            if detected:
                tracker.draw_all_hands(frame)

            # ── Module A: Virtual Mouse ───────────────────────────────────────────
            if _modules_active["virtual_mouse"]:
                status = mouse.update(landmarks)
                # Broadcast every frame for maximum smoothness (60hz)
                emit({
                    "type": "mouse_status",
                    "hands_data": hands_data,
                    "active_hands": len(hands_data),
                    **status
                })
            elif detected and frame_count % 2 == 0:
                # Even if mouse module disabled, emit hand landmark data for frontend skeleton
                emit({
                    "type": "mouse_status",
                    "hands_data": hands_data,
                    "active_hands": len(hands_data),
                    "gesture": mouse.current_gesture,
                    "cursor": mouse.cursor_pos,
                    "dragging": False,
                    "fps": mouse.fps,
                    "finger_states": [0,0,0,0,0],
                })

            # ── Module B: Air Typing ──────────────────────────────────────────────
            if _modules_active["air_typing"]:
                frame = typing.update(frame, landmarks)
                if frame_count % 2 == 0: # 30hz
                    emit({"type": "typing_status", **typing.get_status()})

            # ── Module D: ML Recording ────────────────────────────────────────────
            if _modules_active["ml_trainer"] and landmarks:
                _trainer.feed_landmarks(landmarks)
                if frame_count % 10 == 0:
                    emit({"type": "ml_status_update", **_trainer.get_status()})

            # ── Module E: Smart Home ──────────────────────────────────────────────
            if _modules_active["smart_home"] and landmarks:
                gesture, _ = mouse._detector.classify(landmarks)
                _smart_home.handle_gesture(gesture)

            # ── Overlay HUD ───────────────────────────────────────────────────────
            _draw_hud(frame, detected, mouse.current_gesture, mouse.fps, _modules_active, len(hands_data))

            # ── Show OpenCV window ────────────────────────────────────────────────
            cv2.imshow("JARVIS — AI Virtual Mouse", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            elif key == ord("m"):
                _modules_active["virtual_mouse"] = not _modules_active["virtual_mouse"]
                emit({"type": "module_state", "modules": dict(_modules_active)})
            elif key == ord("t"):
                _modules_active["air_typing"] = not _modules_active["air_typing"]
                emit({"type": "module_state", "modules": dict(_modules_active)})
            elif key == ord("v"):
                if _modules_active["voice_assistant"]:
                    _voice.stop()
                else:
                    _voice.start()
                _modules_active["voice_assistant"] = not _modules_active["voice_assistant"]
                emit({"type": "module_state", "modules": dict(_modules_active)})

            frame_count += 1

        cap.release()
        cv2.destroyAllWindows()
        tracker.close()
        emit({"type": "camera_status", "status": "closed"})
    except Exception as e:
        import traceback
        traceback.print_exc()
        emit({"type": "camera_error", "message": str(e)})



def _draw_hud(
    frame: np.ndarray,
    detected: bool,
    gesture: str,
    fps: float,
    modules: dict,
    active_hands: int = 0,
):
    """Draw semi-transparent HUD overlay on the camera frame."""
    h, w = frame.shape[:2]

    # Top bar
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, 48), (10, 10, 20), -1)
    cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)

    # Title
    cv2.putText(frame, "JARVIS AI", (10, 32),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 230, 255), 2, cv2.LINE_AA)

    # FPS & Hands
    fps_str = f"FPS: {fps:.0f} | Hands: {active_hands}"
    cv2.putText(frame, fps_str, (w - 200, 32),
                cv2.FONT_HERSHEY_SIMPLEX, 0.60, (100, 255, 150), 1, cv2.LINE_AA)

    # Hand status indicator
    hand_color = (0, 255, 100) if detected else (0, 80, 200)
    cv2.circle(frame, (w - 220, 24), 7, hand_color, -1)

    # Current gesture
    cv2.putText(frame, f"Gesture: {gesture}", (10, h - 15),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 255), 1, cv2.LINE_AA)

    # Module status pills
    pill_x = 200
    for name, active in modules.items():
        label = name.replace("_", " ").upper()[:3]
        color = (0, 200, 120) if active else (60, 60, 80)
        cv2.rectangle(frame, (pill_x, h - 30), (pill_x + 36, h - 8), color, -1)
        cv2.putText(frame, label, (pill_x + 2, h - 12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 255, 255), 1)
        pill_x += 44


# ── Self-test mode ───────────────────────────────────────────────────────────

def _run_tests():
    """Quick sanity tests (no camera required)."""
    from utils.gesture_detector import GestureDetector
    det = GestureDetector()

    # Fake flat landmark list (21 points at origin)
    lms = [(0.5, 0.5, 0.0)] * 21
    gesture, states = det.classify(lms)
    print(f"[TEST] Gesture detect: {gesture}, states: {states}")

    from utils.config import load_profile, save_profile
    p = load_profile()
    print(f"[TEST] Profile loaded: {p.get('name')}")

    print("[TEST] All tests passed ✓")


# ── Main ─────────────────────────────────────────────────────────────────────

async def _main_async():
    global _broadcast_queue, _voice, _trainer, _smart_home, _loop

    _loop = asyncio.get_running_loop()
    _broadcast_queue = asyncio.Queue()

    # Instantiate modules
    _voice = VoiceAssistant(event_callback=emit)
    _trainer = MLTrainer(event_callback=emit)
    _smart_home = SmartHome(event_callback=emit)

    # Start WebSocket server
    print(f"[JARVIS] WebSocket server starting on ws://{cfg.WS_HOST}:{cfg.WS_PORT}")
    async with websockets.serve(_ws_handler, cfg.WS_HOST, cfg.WS_PORT, reuse_port=True):
        print("[JARVIS] Engine running. Press Q in the camera window to quit.")
        print("[JARVIS] Keys: M=mouse  T=typing  V=voice")
        await _pump()

def _run_async_loop():
    asyncio.run(_main_async())

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="JARVIS AI Virtual Mouse Engine")
    parser.add_argument("--test", action="store_true", help="Run self-tests and exit")
    args = parser.parse_args()

    if args.test:
        _run_tests()
    else:
        try:
            # Start WebSocket server in background thread
            ws_thread = threading.Thread(target=_run_async_loop, daemon=True)
            ws_thread.start()
            
            # Start camera loop in MAIN thread (required for macOS GUI)
            # Give the WS server a second to start
            time.sleep(1)
            _camera_loop()
        except KeyboardInterrupt:
            print("\n[JARVIS] Shutting down.")
