"""
gesture_detector.py — Classifies hand landmarks into named gestures.

Finger state encoding (index 0-4): [thumb, index, middle, ring, pinky]
  1 = extended / up,  0 = folded / down
"""

import numpy as np
from typing import List, Tuple, Optional
from utils.hand_tracker import HandTracker
import utils.config as cfg


class GestureDetector:
    """
    Stateless gesture classifier. Feed it landmarks from HandTracker
    and it returns the current gesture name.
    """

    # Landmark indices (mirrors HandTracker constants)
    TIP_IDS   = [4, 8, 12, 16, 20]  # thumb, index, middle, ring, pinky tips
    DIP_IDS   = [3, 7, 11, 15, 19]  # one joint below each tip
    MCP_IDS   = [2, 5, 9, 13, 17]   # knuckle joints

    def __init__(self, gesture_map: Optional[dict] = None):
        self.gesture_map = gesture_map or cfg.GESTURE_MAP
        # Thresholds
        self.pinch_thresh = cfg.DRAG_PINCH_THRESHOLD

    # ── Finger State ──────────────────────────────────────────────────────────

    def finger_states(
        self, landmarks: List[Tuple[float, float, float]]
    ) -> List[int]:
        """
        Return [thumb, index, middle, ring, pinky] — 1 if finger is extended.
        Uses orientation-invariant distance ratios from wrist to tip vs MCP.
        """
        if not landmarks or len(landmarks) < 21:
            return [0, 0, 0, 0, 0]

        states = []
        wrist = landmarks[0]

        # --- Thumb (distance to Pinky MCP 17) ---
        t_tip = landmarks[4]
        t_ip  = landmarks[3]
        p_mcp = landmarks[17]
        dist_tip_pinky = np.hypot(t_tip[0] - p_mcp[0], t_tip[1] - p_mcp[1])
        dist_ip_pinky  = np.hypot(t_ip[0] - p_mcp[0], t_ip[1] - p_mcp[1])
        states.append(1 if dist_tip_pinky > dist_ip_pinky * 1.15 else 0)

        # --- Fingers 1-4 (Index, Middle, Ring, Pinky) ---
        # Distance ratio: Tip distance to Wrist vs PIP/MCP distance to Wrist
        for i in range(1, 5):
            tip = landmarks[self.TIP_IDS[i]]
            pip = landmarks[self.DIP_IDS[i] - 1] # PIP joint (one below DIP)
            
            d_tip = np.hypot(tip[0] - wrist[0], tip[1] - wrist[1])
            d_pip = np.hypot(pip[0] - wrist[0], pip[1] - wrist[1])
            
            states.append(1 if d_tip > d_pip * 1.15 else 0)

        return states

    def encode_state(self, states: List[int]) -> str:
        """Convert finger states list to string key, e.g. [0,1,1,0,0] → '01100'."""
        return "".join(str(s) for s in states)

    # ── Gesture Classification ────────────────────────────────────────────────

    def classify(
        self, landmarks: List[Tuple[float, float, float]]
    ) -> Tuple[str, List[int]]:
        """
        Main classification entry point.
        Returns (gesture_name, finger_states).
        """
        if not landmarks or len(landmarks) < 21:
            return "NONE", [0, 0, 0, 0, 0]

        states = self.finger_states(landmarks)
        key = self.encode_state(states)

        # Direct map lookup first
        gesture = self.gesture_map.get(key, "UNKNOWN")

        # Scale-invariant pinch checks
        wrist = landmarks[0]
        middle_mcp = landmarks[9]
        hand_scale = max(0.01, np.hypot(middle_mcp[0] - wrist[0], middle_mcp[1] - wrist[1]))

        t = landmarks[4]   # Thumb tip
        i = landmarks[8]   # Index tip
        m = landmarks[12]  # Middle tip

        index_pinch_dist = np.hypot(t[0] - i[0], t[1] - i[1])
        middle_pinch_dist = np.hypot(t[0] - m[0], t[1] - m[1])

        index_ratio = index_pinch_dist / hand_scale
        middle_ratio = middle_pinch_dist / hand_scale

        # Scale invariant ratio or raw threshold
        if index_ratio < 0.38 or index_pinch_dist < self.pinch_thresh:
            gesture = "LEFT_CLICK"
        elif middle_ratio < 0.38 or middle_pinch_dist < self.pinch_thresh:
            gesture = "RIGHT_CLICK"

        return gesture, states

    # ── Measurements ─────────────────────────────────────────────────────────

    def pinch_distance(
        self, landmarks: List[Tuple[float, float, float]]
    ) -> float:
        """Normalised Euclidean distance between thumb tip and index tip."""
        t = landmarks[4]   # thumb tip
        i = landmarks[8]   # index tip
        return np.hypot(t[0] - i[0], t[1] - i[1])

    def index_tip(
        self, landmarks: List[Tuple[float, float, float]]
    ) -> Tuple[float, float]:
        """Normalised (x, y) of index fingertip."""
        lm = landmarks[8]
        return lm[0], lm[1]

    def thumb_tip(
        self, landmarks: List[Tuple[float, float, float]]
    ) -> Tuple[float, float]:
        lm = landmarks[4]
        return lm[0], lm[1]

    def midpoint_index_thumb(
        self, landmarks: List[Tuple[float, float, float]]
    ) -> Tuple[float, float]:
        t = self.thumb_tip(landmarks)
        i = self.index_tip(landmarks)
        return HandTracker.midpoint(t, i)

    def index_middle_distance(
        self, landmarks: List[Tuple[float, float, float]]
    ) -> float:
        """Normalised Euclidean distance between index tip and middle tip."""
        i = landmarks[8]   # index tip
        m = landmarks[12]  # middle tip
        return np.hypot(i[0] - m[0], i[1] - m[1])

    def wrist_y(self, landmarks: List[Tuple[float, float, float]]) -> float:
        return landmarks[0][1]

    def palm_center(
        self, landmarks: List[Tuple[float, float, float]]
    ) -> Tuple[float, float]:
        """Average of wrist + 4 MCP knuckles."""
        pts = [landmarks[0]] + [landmarks[i] for i in self.MCP_IDS]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return float(np.mean(xs)), float(np.mean(ys))

    def hand_openness(
        self, landmarks: List[Tuple[float, float, float]]
    ) -> float:
        """
        Average distance from palm center to each fingertip.
        High → open hand. Low → fist.
        """
        center = self.palm_center(landmarks)
        tips = [landmarks[i] for i in self.TIP_IDS]
        dists = [HandTracker.distance(center, (t[0], t[1])) for t in tips]
        return float(np.mean(dists))

    # ── Gesture Map Customization ─────────────────────────────────────────────

    def update_gesture_map(self, new_map: dict):
        """Hot-swap the gesture→action map (from user profile)."""
        self.gesture_map = new_map
