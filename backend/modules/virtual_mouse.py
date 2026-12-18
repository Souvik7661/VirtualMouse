"""
virtual_mouse.py — Module A: Virtual Mouse Engine

Maps hand landmarks to cursor movement and click actions,
implementing full AC Touchpad-style gestures:

  1-finger:  Cursor move
  2-finger:  Scroll (up/down/left/right) + Zoom (pinch/spread)
  3-finger:  Drag (select text / drag window)
  4-finger:  Swipe up (Mission Control), down (App Exposé),
             left/right (Desktop switching)
  5-finger:  Spread (Show Desktop), pinch (Launchpad)
  Pinch:     Thumb+Index = Left Click, Thumb+Middle = Right Click
"""

import time
import collections
import numpy as np
from typing import List, Tuple, Optional

import utils.config as cfg
from utils.gesture_detector import GestureDetector
from utils.action_engine import ActionEngine


class LowPassFilter:
    def __init__(self, alpha: float = 1.0):
        self._alpha = alpha
        self._y: Optional[float] = None

    def filter(self, value: float, alpha: Optional[float] = None) -> float:
        if alpha is not None:
            self._alpha = alpha
        if self._y is None:
            self._y = value
        else:
            self._y = self._alpha * value + (1.0 - self._alpha) * self._y
        return self._y

    def reset(self):
        self._y = None


class OneEuroFilter:
    """
    1-Euro Filter for adaptive signal smoothing.
    Eliminates jitter when stationary, zero lag when moving fast.
    """
    def __init__(
        self,
        freq: float = 60.0,
        min_cutoff: float = cfg.ONE_EURO_MIN_CUTOFF,
        beta: float = cfg.ONE_EURO_BETA,
        d_cutoff: float = cfg.ONE_EURO_D_CUTOFF,
    ):
        self._freq = freq
        self._min_cutoff = min_cutoff
        self._beta = beta
        self._d_cutoff = d_cutoff
        self._x_filter = LowPassFilter()
        self._dx_filter = LowPassFilter()
        self._last_time: Optional[float] = None

    def _alpha(self, cutoff: float) -> float:
        tau = 1.0 / (2 * np.pi * max(1e-4, cutoff))
        te = 1.0 / max(1.0, self._freq)
        return 1.0 / (1.0 + tau / te)

    def filter(self, x: float, timestamp: Optional[float] = None) -> float:
        now = timestamp or time.time()
        if self._last_time is not None:
            dt = now - self._last_time
            if dt > 0:
                self._freq = 1.0 / dt
        self._last_time = now

        prev_x = self._x_filter._y
        dx = 0.0 if prev_x is None else (x - prev_x) * self._freq
        edx = self._dx_filter.filter(dx, self._alpha(self._d_cutoff))

        cutoff = self._min_cutoff + self._beta * abs(edx)
        return self._x_filter.filter(x, self._alpha(cutoff))

    def reset(self):
        self._x_filter.reset()
        self._dx_filter.reset()
        self._last_time = None


class VirtualMouse:
    """
    Translates hand landmark data into smooth mouse control.
    Uses 1-Euro Filter for zero-lag adaptive smoothing.
    """

    def __init__(
        self,
        screen_width: int,
        screen_height: int,
        frame_width: int = cfg.FRAME_WIDTH,
        frame_height: int = cfg.FRAME_HEIGHT,
        smoothing: int = cfg.SMOOTHING_FACTOR,
        sensitivity: float = cfg.CURSOR_SENSITIVITY,
    ):
        self.screen_w = screen_width
        self.screen_h = screen_height
        self.frame_w = frame_width
        self.frame_h = frame_height
        self.sensitivity = sensitivity

        self._detector = GestureDetector()
        self._engine = ActionEngine()

        # 1-Euro Filters for X and Y coordinates
        self._euro_x = OneEuroFilter(freq=60.0)
        self._euro_y = OneEuroFilter(freq=60.0)

        # ── General state ────────────────────────────────────────────────────
        self._prev_gesture: str = "UNKNOWN"
        self._drag_active: bool = False

        # ── Two-finger state (scroll / zoom) ─────────────────────────────────
        self._two_finger_anchor_x: Optional[float] = None
        self._two_finger_anchor_y: Optional[float] = None
        self._two_finger_anchor_dist: Optional[float] = None  # for zoom

        # ── Four-finger state (swipe direction) ──────────────────────────────
        self._four_finger_anchor_x: Optional[float] = None
        self._four_finger_anchor_y: Optional[float] = None
        self._four_finger_cooldown: float = 0.0

        # ── Five-finger state (spread / pinch) ───────────────────────────────
        self._five_finger_anchor_openness: Optional[float] = None
        self._five_finger_cooldown: float = 0.0

        # ── Stats (sent to dashboard) ────────────────────────────────────────
        self.current_gesture: str = "NONE"
        self.cursor_pos: Tuple[int, int] = (0, 0)
        self.fps: float = 0.0
        self._frame_times: collections.deque = collections.deque(maxlen=30)

    # ── Active region mapping ─────────────────────────────────────────────────

    def _map_to_screen(
        self, norm_x: float, norm_y: float
    ) -> Tuple[int, int]:
        """
        Map normalised [0,1] coords (inside a centre-cropped frame region)
        to full-screen pixel coordinates with sensitivity scaling.
        """
        margin_x = 0.15
        margin_y = 0.15
        clamped_x = max(margin_x, min(1 - margin_x, norm_x))
        clamped_y = max(margin_y, min(1 - margin_y, norm_y))

        screen_x = np.interp(clamped_x, [margin_x, 1 - margin_x], [0, self.screen_w])
        screen_y = np.interp(clamped_y, [margin_y, 1 - margin_y], [0, self.screen_h])

        cx, cy = self.screen_w // 2, self.screen_h // 2
        screen_x = cx + (screen_x - cx) * self.sensitivity
        screen_y = cy + (screen_y - cy) * self.sensitivity

        return (
            int(np.clip(screen_x, 0, self.screen_w - 1)),
            int(np.clip(screen_y, 0, self.screen_h - 1)),
        )

    def _update_alpha(self, smoothing: int):
        # Scale 1-10 tuning parameters for 1-Euro Filter
        smoothing = max(1, min(10, smoothing))
        self._euro_x._min_cutoff = 2.0 / smoothing
        self._euro_y._min_cutoff = 2.0 / smoothing

    def _smooth_position(self, x: int, y: int) -> Tuple[int, int]:
        """Apply 1-Euro Filter for zero-lag dynamic smoothing."""
        now = time.time()
        fx = int(self._euro_x.filter(float(x), now))
        fy = int(self._euro_y.filter(float(y), now))
        return fx, fy

    # ── Main update ──────────────────────────────────────────────────────────

    def update(
        self, landmarks: Optional[List[Tuple[float, float, float]]]
    ) -> dict:
        """
        Call every frame with the current hand landmarks (or None).
        Returns a dict with status info for the WebSocket broadcast.
        """
        t0 = time.time()
        status = {
            "gesture": "NONE",
            "cursor": self.cursor_pos,
            "dragging": self._drag_active,
            "fps": self.fps,
        }

        if landmarks is None:
            # Release drag if hand disappears
            if self._drag_active:
                self._engine.stop_drag()
                self._drag_active = False
            self._reset_multi_finger_state()
            self._update_fps(t0)
            return status

        gesture, states = self._detector.classify(landmarks)
        self.current_gesture = gesture
        status["gesture"] = gesture
        status["finger_states"] = states

        # ── CURSOR MOVE ──────────────────────────────────────────────────────
        # We only move on CURSOR_MOVE or DRAG.
        # During LEFT_CLICK/RIGHT_CLICK we freeze the cursor to prevent 
        # rapid shaking caused by Mediapipe noise when fingers overlap (pinch).
        if gesture in ("CURSOR_MOVE", "DRAG"):
            ix, iy = self._detector.index_tip(landmarks)
            raw_sx, raw_sy = self._map_to_screen(ix, iy)
            sx, sy = self._smooth_position(raw_sx, raw_sy)
            self._engine.move_cursor(sx, sy)
            self.cursor_pos = (sx, sy)
            status["cursor"] = (sx, sy)

        # ── 2-FINGER: SCROLL (up/down, left/right) + ZOOM ────────────────────
        if gesture == "TWO_FINGER_ACTION":
            self._handle_two_finger(landmarks)
        else:
            self._two_finger_anchor_x = None
            self._two_finger_anchor_y = None
            self._two_finger_anchor_dist = None

        # ── 3-FINGER: DRAG ───────────────────────────────────────────────────
        if gesture == "DRAG":
            if not self._drag_active:
                self._engine.start_drag()
                self._drag_active = True
            # Movement already handled in CURSOR_MOVE block above
        else:
            if self._drag_active:
                self._engine.stop_drag()
                self._drag_active = False

        # ── 4/5-FINGER: MISSION CONTROL / APP EXPOSÉ / DESKTOP SWITCH ────────
        if gesture == "MULTI_FINGER_ACTION":
            self._handle_multi_finger(landmarks)
        else:
            self._four_finger_anchor_x = None
            self._four_finger_anchor_y = None
            self._five_finger_anchor_openness = None

        # ── PINCH CLICKS ─────────────────────────────────────────────────────
        if gesture == "LEFT_CLICK" and self._prev_gesture != "LEFT_CLICK":
            self._engine.left_click()

        elif gesture == "RIGHT_CLICK" and self._prev_gesture != "RIGHT_CLICK":
            self._engine.right_click()

        elif gesture == "DOUBLE_CLICK" and self._prev_gesture != "DOUBLE_CLICK":
            self._engine.double_click()

        status["dragging"] = self._drag_active
        self._prev_gesture = gesture
        self._update_fps(t0)
        status["fps"] = self.fps
        return status

    # ── Two-Finger Handler ───────────────────────────────────────────────────

    def _handle_two_finger(self, landmarks):
        """
        Two fingers (index + middle) extended:
          • Vertical wrist movement   → scroll up / down
          • Horizontal wrist movement → scroll left / right (hscroll)
          • Index-middle distance change → zoom in / out
        """
        wrist_x = landmarks[0][0]
        wrist_y = landmarks[0][1]
        im_dist = self._detector.index_middle_distance(landmarks)

        # First frame: set anchors
        if self._two_finger_anchor_y is None:
            self._two_finger_anchor_x = wrist_x
            self._two_finger_anchor_y = wrist_y
            self._two_finger_anchor_dist = im_dist
            return

        dy = wrist_y - self._two_finger_anchor_y
        dx = wrist_x - self._two_finger_anchor_x
        dd = im_dist - self._two_finger_anchor_dist

        step_threshold = 0.015

        # ── Zoom detection (finger distance change) ──────────────────────────
        if abs(dd) > 0.04:
            if dd > 0:
                self._engine.zoom_in()
            else:
                self._engine.zoom_out()
            self._two_finger_anchor_dist = im_dist
            return  # Don't also scroll in the same frame

        # ── Vertical scroll ──────────────────────────────────────────────────
        if abs(dy) > step_threshold:
            steps = int(abs(dy) / step_threshold)
            if dy > 0:
                self._engine.scroll_down(steps)
            else:
                self._engine.scroll_up(steps)
            self._two_finger_anchor_y += steps * step_threshold * (1 if dy > 0 else -1)

        # ── Horizontal scroll ────────────────────────────────────────────────
        if abs(dx) > step_threshold * 2:
            hsteps = int(abs(dx) / (step_threshold * 2))
            if dx > 0:
                self._engine.hscroll(hsteps)
            else:
                self._engine.hscroll(-hsteps)
            self._two_finger_anchor_x += hsteps * step_threshold * 2 * (1 if dx > 0 else -1)

    # ── Multi-Finger Handler ──────────────────────────────────────────────────

    def _handle_multi_finger(self, landmarks):
        """
        4 or 5 fingers extended:
          • Swipe up   → Mission Control  (Ctrl+Up)
          • Swipe down → App Exposé       (Ctrl+Down)
          • Swipe left → Desktop right    (Ctrl+Right)
          • Swipe right→ Desktop left     (Ctrl+Left)
          • Spread     → Show Desktop     (Fn+F11)
          • Pinch      → Launchpad        (Fn+F4)
        """
        wrist_x = landmarks[0][0]
        wrist_y = landmarks[0][1]
        openness = self._detector.hand_openness(landmarks)

        if self._four_finger_anchor_x is None:
            self._four_finger_anchor_x = wrist_x
            self._four_finger_anchor_y = wrist_y
            self._five_finger_anchor_openness = openness
            return

        if time.time() < self._four_finger_cooldown:
            return

        dx = wrist_x - self._four_finger_anchor_x
        dy = wrist_y - self._four_finger_anchor_y
        d_open = openness - self._five_finger_anchor_openness

        threshold = 0.06

        # Check for spread / pinch first
        if d_open > 0.04:
            self._engine.show_desktop()
            self._four_finger_cooldown = time.time() + 1.5
            self._four_finger_anchor_x = wrist_x
            self._four_finger_anchor_y = wrist_y
            self._five_finger_anchor_openness = openness
            return
        elif d_open < -0.04:
            self._engine.launchpad()
            self._four_finger_cooldown = time.time() + 1.5
            self._four_finger_anchor_x = wrist_x
            self._four_finger_anchor_y = wrist_y
            self._five_finger_anchor_openness = openness
            return

        # Determine dominant swipe axis
        if abs(dx) > abs(dy) and abs(dx) > threshold:
            if dx > 0:
                self._engine.swipe_right()
            else:
                self._engine.swipe_left()
            self._four_finger_cooldown = time.time() + 1.0
            self._four_finger_anchor_x = wrist_x
            self._four_finger_anchor_y = wrist_y
            self._five_finger_anchor_openness = openness

        elif abs(dy) > abs(dx) and abs(dy) > threshold:
            if dy < 0:
                self._engine.mission_control()
            else:
                self._engine.app_expose()
            self._four_finger_cooldown = time.time() + 1.0
            self._four_finger_anchor_x = wrist_x
            self._four_finger_anchor_y = wrist_y
            self._five_finger_anchor_openness = openness

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _reset_multi_finger_state(self):
        """Reset all multi-finger tracking anchors."""
        self._two_finger_anchor_x = None
        self._two_finger_anchor_y = None
        self._two_finger_anchor_dist = None
        self._four_finger_anchor_x = None
        self._four_finger_anchor_y = None
        self._five_finger_anchor_openness = None

    def _update_fps(self, t0: float):
        elapsed = time.time() - t0
        self._frame_times.append(elapsed)
        if self._frame_times:
            self.fps = round(1.0 / (np.mean(self._frame_times) or 1e-6), 1)

    # ── Config hot-reload ─────────────────────────────────────────────────────

    def apply_profile(self, profile: dict):
        self.sensitivity = profile.get("cursor_sensitivity", cfg.CURSOR_SENSITIVITY)
        new_size = profile.get("smoothing", cfg.SMOOTHING_FACTOR)
        self._update_alpha(new_size)
        self._engine.scroll_sensitivity = profile.get(
            "scroll_sensitivity", cfg.SCROLL_SENSITIVITY
        )
        self._engine.click_cooldown = profile.get(
            "click_cooldown_ms", cfg.CLICK_COOLDOWN_MS
        ) / 1000.0
        gesture_map = profile.get("gesture_map")
        if gesture_map:
            self._detector.update_gesture_map(gesture_map)
