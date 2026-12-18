"""
smart_home.py — Module E: Smart Home Integration

Gesture-controlled IoT device management.
In simulator mode (default) devices are virtual.
Supports real integration via MQTT + Philips Hue REST API.
"""

import threading
import time
import json
import requests
from typing import Callable, Optional, Dict, Any

import utils.config as cfg


# ── Device Registry ──────────────────────────────────────────────────────────

DEFAULT_DEVICES = {
    "living_room_light": {"name": "Living Room Light", "type": "light", "state": False, "brightness": 80},
    "bedroom_light":     {"name": "Bedroom Light",     "type": "light", "state": False, "brightness": 60},
    "fan":               {"name": "Ceiling Fan",       "type": "fan",   "state": False, "speed": 2},
    "ac":                {"name": "Air Conditioner",   "type": "ac",    "state": False, "temp": 24},
    "tv":                {"name": "Smart TV",          "type": "tv",    "state": False, "channel": 1, "volume": 30},
    "smart_plug_1":      {"name": "Smart Plug 1",      "type": "plug",  "state": False},
}

# Gesture → smart home action mapping
GESTURE_DEVICE_MAP = {
    "PALM_OPEN":  ("living_room_light", "toggle"),
    "PINKY_WAVE": ("bedroom_light",     "toggle"),
}


class SmartHome:
    """
    Smart Home controller. Manages a local device registry (simulator)
    and optionally routes to real MQTT / Philips Hue endpoints.
    """

    def __init__(
        self,
        event_callback: Optional[Callable[[dict], None]] = None,
        simulator: bool = None,
    ):
        self._callback = event_callback
        self._simulator = simulator if simulator is not None else cfg.SMART_HOME_SIMULATOR
        self._devices: Dict[str, Dict[str, Any]] = {
            k: dict(v) for k, v in DEFAULT_DEVICES.items()
        }
        self._gesture_map = GESTURE_DEVICE_MAP.copy()
        self._action_cooldowns: Dict[str, float] = {}
        self._cooldown_sec = 1.5   # min seconds between same device action

    # ── Gesture Hook ──────────────────────────────────────────────────────────

    def handle_gesture(self, gesture: str) -> Optional[dict]:
        """
        Called by the main loop with the current gesture name.
        Returns the action result dict if an action was fired, else None.
        """
        if gesture not in self._gesture_map:
            return None

        device_id, action = self._gesture_map[gesture]
        now = time.time()
        key = f"{device_id}_{action}"
        if now - self._action_cooldowns.get(key, 0) < self._cooldown_sec:
            return None  # cooldown

        self._action_cooldowns[key] = now
        return self.execute(device_id, action)

    # ── Action Executor ───────────────────────────────────────────────────────

    def execute(self, device_id: str, action: str, value: Any = None) -> dict:
        """Execute an action on a device and return result."""
        if device_id not in self._devices:
            result = {"success": False, "error": f"Unknown device: {device_id}"}
            self._emit({"type": "smart_home_action", **result})
            return result

        dev = self._devices[device_id]

        if action == "toggle":
            dev["state"] = not dev["state"]
        elif action == "on":
            dev["state"] = True
        elif action == "off":
            dev["state"] = False
        elif action == "set_brightness" and "brightness" in dev:
            dev["brightness"] = max(0, min(100, int(value or 50)))
        elif action == "set_temp" and "temp" in dev:
            dev["temp"] = max(16, min(30, int(value or 24)))
        elif action == "set_channel" and "channel" in dev:
            dev["channel"] = max(1, int(value or 1))
        elif action == "set_speed" and "speed" in dev:
            dev["speed"] = max(0, min(5, int(value or 1)))
        elif action == "volume_up" and "volume" in dev:
            dev["volume"] = min(100, dev["volume"] + 5)
        elif action == "volume_down" and "volume" in dev:
            dev["volume"] = max(0, dev["volume"] - 5)

        result = {
            "success": True,
            "device_id": device_id,
            "device_name": dev["name"],
            "action": action,
            "new_state": dict(dev),
        }

        # Route to real device if not in simulator mode
        if not self._simulator:
            threading.Thread(
                target=self._route_to_real_device,
                args=(device_id, action, value),
                daemon=True,
            ).start()

        self._emit({"type": "smart_home_action", **result})
        return result

    # ── Real Device Routing ───────────────────────────────────────────────────

    def _route_to_real_device(self, device_id: str, action: str, value: Any):
        """
        Route action to real device. Currently supports Philips Hue.
        Extend here for MQTT, Google Nest, Alexa etc.
        """
        dev = self._devices.get(device_id, {})
        if dev.get("type") == "light" and cfg.HUE_BRIDGE_IP and cfg.HUE_API_KEY:
            self._hue_control(device_id, action, value)

    def _hue_control(self, device_id: str, action: str, value: Any):
        """Philips Hue REST API control."""
        try:
            light_id = device_id.split("_")[-1]  # crude mapping
            url = f"http://{cfg.HUE_BRIDGE_IP}/api/{cfg.HUE_API_KEY}/lights/{light_id}/state"
            dev = self._devices[device_id]
            payload = {"on": dev["state"]}
            if "brightness" in dev:
                payload["bri"] = int(dev["brightness"] / 100 * 254)
            requests.put(url, json=payload, timeout=2)
        except Exception as e:
            self._emit({"type": "smart_home_error", "message": str(e)})

    # ── Accessors ─────────────────────────────────────────────────────────────

    def get_all_devices(self) -> dict:
        return {k: dict(v) for k, v in self._devices.items()}

    def update_gesture_map(self, new_map: dict):
        self._gesture_map = new_map

    def _emit(self, data: dict):
        if self._callback:
            try:
                self._callback(data)
            except Exception:
                pass

    def get_status(self) -> dict:
        return {
            "simulator": self._simulator,
            "devices": self.get_all_devices(),
            "gesture_map": self._gesture_map,
        }
