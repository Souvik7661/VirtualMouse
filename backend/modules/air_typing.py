"""
air_typing.py — Module B: Air Typing System

Renders a virtual QWERTY keyboard overlay on the camera frame.
Tracks index fingertip hover over keys; uses dwell-time to select.
Injects selected characters into the active OS application.
"""

import time
import cv2
import numpy as np
from typing import List, Tuple, Optional, Dict

import utils.config as cfg
from utils.action_engine import ActionEngine


# ── Keyboard Layout ──────────────────────────────────────────────────────────

QWERTY_ROWS = [
    ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
    ["A", "S", "D", "F", "G", "H", "J", "K", "L", ";"],
    ["Z", "X", "C", "V", "B", "N", "M", ",", ".", "?"],
    ["SPACE", "BKSP", "ENTER"],
]

SPECIAL_KEYS = {
    "SPACE": " ",
    "BKSP": "\x08",      # backspace
    "ENTER": "\n",
}

# Colour theme
COLOR_KEY_IDLE   = (40, 40, 70)
COLOR_KEY_HOVER  = (0, 180, 120)
COLOR_KEY_SELECT = (0, 255, 200)
COLOR_KEY_TEXT   = (220, 220, 255)
COLOR_BG         = (15, 15, 30)


class AirTyping:
    """
    QWERTY virtual keyboard rendered via OpenCV.

    Call update(frame, landmarks) every camera frame.
    When a key is selected it is injected via pyautogui.
    """

    def __init__(
        self,
        frame_width: int = cfg.FRAME_WIDTH,
        frame_height: int = cfg.FRAME_HEIGHT,
        dwell_ms: int = cfg.DWELL_TIME_MS,
        scale: float = cfg.KEYBOARD_SCALE,
    ):
        self.frame_w = frame_width
        self.frame_h = frame_height
        self.dwell_ms = dwell_ms

        self._engine = ActionEngine()
        self._typed_text: str = ""

        # EMA filter state for smooth tracking
        self._ema_x: Optional[float] = None
        self._ema_y: Optional[float] = None
        self._alpha = 0.3  # Base smoothing factor

        # Keyboard layout geometry
        self._key_rects: Dict[str, Tuple[int, int, int, int]] = {}  # key → (x,y,w,h)
        self._build_layout(scale)

        # Dwell tracking
        self._hover_key: Optional[str] = None
        self._hover_start: float = 0.0
        self._last_typed: float = 0.0
        self._cooldown = 0.5   # seconds between selections

        # Overlay position (bottom third of frame)
        self.overlay_y = int(frame_height * 0.55)

    # ── Layout Builder ────────────────────────────────────────────────────────

    def _build_layout(self, scale: float):
        """Pre-compute pixel rect for every key."""
        key_w = int(48 * scale)
        key_h = int(44 * scale)
        gap = int(4 * scale)
        start_x = 10
        start_y = 0   # relative to overlay_y

        for row_i, row in enumerate(QWERTY_ROWS):
            x = start_x + row_i * int(key_w * 0.3)  # slight indent per row
            y = start_y + row_i * (key_h + gap)

            for key in row:
                w = key_w
                if key == "SPACE":
                    w = key_w * 5
                elif key in ("BKSP", "ENTER"):
                    w = int(key_w * 1.5)

                self._key_rects[key] = (x, y, w, key_h)
                x += w + gap

    # ── Rendering ─────────────────────────────────────────────────────────────

    def _draw_keyboard(
        self, frame: np.ndarray, hover_key: Optional[str], dwell_pct: float
    ) -> np.ndarray:
        """Draw the keyboard overlay on the lower portion of the frame."""
        oy = self.overlay_y

        # Semi-transparent background panel
        overlay = frame.copy()
        panel_h = self.frame_h - oy
        cv2.rectangle(overlay, (0, oy), (self.frame_w, self.frame_h), COLOR_BG, -1)
        cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)

        for key, (kx, ky, kw, kh) in self._key_rects.items():
            abs_y = oy + ky
            # Colour
            if key == hover_key:
                color = COLOR_KEY_SELECT if dwell_pct >= 1.0 else COLOR_KEY_HOVER
                # Dwell progress bar inside key
                bar_w = int(kw * dwell_pct)
                cv2.rectangle(frame, (kx, abs_y + kh - 5), (kx + bar_w, abs_y + kh), COLOR_KEY_SELECT, -1)
            else:
                color = COLOR_KEY_IDLE

            # Key background (rounded rect via filled rect + circle corners)
            cv2.rectangle(frame, (kx + 3, abs_y + 3), (kx + kw - 3, abs_y + kh - 3), color, -1)
            cv2.rectangle(frame, (kx, abs_y), (kx + kw, abs_y + kh), (80, 80, 120), 1)

            # Key label
            label = key if key not in ("SPACE",) else "SPC"
            font_scale = 0.45 if len(label) == 1 else 0.35
            tw, th = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, 1)[0]
            tx = kx + (kw - tw) // 2
            ty = abs_y + (kh + th) // 2
            cv2.putText(frame, label, (tx, ty), cv2.FONT_HERSHEY_SIMPLEX,
                        font_scale, COLOR_KEY_TEXT, 1, cv2.LINE_AA)

        # Typed text display
        display = self._typed_text[-40:]   # last 40 chars
        cv2.rectangle(frame, (0, oy - 36), (self.frame_w, oy - 2), (20, 20, 50), -1)
        cv2.putText(frame, display, (10, oy - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 200), 1, cv2.LINE_AA)

        # Fingertip dot indicator
        return frame

    # ── Hit Testing ───────────────────────────────────────────────────────────

    def _hit_key(self, px: int, py: int) -> Optional[str]:
        """Return the key under finger pixel (px, py) or None."""
        oy = self.overlay_y
        rel_y = py - oy
        for key, (kx, ky, kw, kh) in self._key_rects.items():
            if kx <= px <= kx + kw and ky <= rel_y <= ky + kh:
                return key
        return None

    # ── Smoothing ─────────────────────────────────────────────────────────────

    def _smooth_position(self, x: float, y: float) -> Tuple[int, int]:
        """Apply Adaptive Exponential Moving Average to smooth the typing cursor."""
        if self._ema_x is None or self._ema_y is None:
            self._ema_x, self._ema_y = x, y
            return int(x), int(y)

        dist = np.hypot(x - self._ema_x, y - self._ema_y)
        if dist < 2.0:
            return int(self._ema_x), int(self._ema_y)
            
        velocity_factor = min(1.0, dist / 40.0)
        dynamic_alpha = self._alpha + (1.0 - self._alpha) * velocity_factor
        
        self._ema_x = dynamic_alpha * x + (1 - dynamic_alpha) * self._ema_x
        self._ema_y = dynamic_alpha * y + (1 - dynamic_alpha) * self._ema_y

        return int(self._ema_x), int(self._ema_y)

    # ── Main Update ──────────────────────────────────────────────────────────

    def update(
        self,
        frame: np.ndarray,
        landmarks: Optional[List[Tuple[float, float, float]]],
    ) -> np.ndarray:
        """
        Render keyboard on frame. If landmarks present, track fingertip
        and fire key selection on dwell completion.
        Returns annotated frame.
        """
        hover_key = None
        dwell_pct = 0.0

        if landmarks is not None:
            # Index fingertip pixel position with zero-lag smoothing
            h, w, _ = frame.shape
            raw_ix = landmarks[8][0] * w
            raw_iy = landmarks[8][1] * h
            
            ix, iy = self._smooth_position(raw_ix, raw_iy)

            # Draw fingertip dot
            cv2.circle(frame, (ix, iy), 10, (0, 255, 180), -1)
            cv2.circle(frame, (ix, iy), 12, (255, 255, 255), 2)

            hit = self._hit_key(ix, iy)

            # Pinch tap check (Thumb tip 4 to Index tip 8 distance)
            t = landmarks[4]
            i = landmarks[8]
            pinch_dist = np.hypot(t[0] - i[0], t[1] - i[1])
            is_pinching = pinch_dist < 0.05

            if hit:
                now = time.time()
                if hit != self._hover_key:
                    self._hover_key = hit
                    self._hover_start = now
                elapsed = now - self._hover_start
                dwell_pct = min(elapsed / (self.dwell_ms / 1000.0), 1.0)
                hover_key = hit

                # Fire key if dwell complete OR user pinches finger
                if (dwell_pct >= 1.0 or is_pinching) and (now - self._last_typed > self._cooldown):
                    self._fire_key(hit)
                    self._last_typed = now
                    self._hover_key = None  # reset hover
            else:
                self._hover_key = None

        frame = self._draw_keyboard(frame, hover_key, dwell_pct)
        return frame

    # ── Key Firing ────────────────────────────────────────────────────────────

    def _fire_key(self, key: str):
        """Inject the key into the OS and update typed buffer."""
        char = SPECIAL_KEYS.get(key, key.lower())

        if key == "BKSP":
            self._engine.type_key("backspace")
            self._typed_text = self._typed_text[:-1]
        elif key == "ENTER":
            self._engine.type_key("enter")
            self._typed_text += "\n"
        elif key == "SPACE":
            self._engine.type_key("space")
            self._typed_text += " "
        else:
            self._engine.type_string(char, interval=0)
            self._typed_text += char

    # ── Accessors ─────────────────────────────────────────────────────────────

    @property
    def typed_text(self) -> str:
        return self._typed_text

    def clear_text(self):
        self._typed_text = ""

    def get_status(self) -> dict:
        return {
            "typed_text": self._typed_text,
            "hover_key": self._hover_key,
            "mode": "qwerty",
        }
