"""
hand_tracker.py — MediaPipe Hands wrapper for landmark detection.
Uses the modern MediaPipe Tasks API (mp.tasks.vision.HandLandmarker)
to remain compatible with Python 3.14.
"""

import cv2
import os
import mediapipe as mp
import numpy as np
from typing import Optional, List, Tuple
import time
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import utils.config as cfg

# ── MediaPipe Hand Connections (for manual drawing) ──────────────────────────
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),           # Thumb
    (0, 5), (5, 6), (6, 7), (7, 8),           # Index
    (5, 9), (9, 10), (10, 11), (11, 12),      # Middle
    (9, 13), (13, 14), (14, 15), (15, 16),    # Ring
    (13, 17), (0, 17), (17, 18), (18, 19), (19, 20)  # Pinky
]

class HandTracker:
    """
    Wraps MediaPipe Hands. Call process(frame) each loop iteration
    to get landmarks for all detected hands.
    """

    # MediaPipe landmark indices
    WRIST = 0
    THUMB_CMC, THUMB_MCP, THUMB_IP, THUMB_TIP = 1, 2, 3, 4
    INDEX_MCP, INDEX_PIP, INDEX_DIP, INDEX_TIP = 5, 6, 7, 8
    MIDDLE_MCP, MIDDLE_PIP, MIDDLE_DIP, MIDDLE_TIP = 9, 10, 11, 12
    RING_MCP, RING_PIP, RING_DIP, RING_TIP = 13, 14, 15, 16
    PINKY_MCP, PINKY_PIP, PINKY_DIP, PINKY_TIP = 17, 18, 19, 20

    def __init__(
        self,
        max_hands: int = cfg.MAX_HANDS,
        detection_confidence: float = cfg.DETECTION_CONFIDENCE,
        tracking_confidence: float = cfg.TRACKING_CONFIDENCE,
    ):
        model_path = os.path.join(os.path.dirname(__file__), 'hand_landmarker.task')
        
        base_options = python.BaseOptions(model_asset_path=model_path)
        options = vision.HandLandmarkerOptions(
            base_options=base_options, 
            running_mode=vision.RunningMode.VIDEO,
            num_hands=max_hands,
            min_hand_detection_confidence=detection_confidence,
            min_hand_presence_confidence=tracking_confidence,
            min_tracking_confidence=tracking_confidence,
        )
        self.detector = vision.HandLandmarker.create_from_options(options)
        self._results = None
        self._start_time = time.monotonic_ns() // 1_000_000

    # ── Core ──────────────────────────────────────────────────────────────────

    def process(self, frame: np.ndarray) -> bool:
        """
        Run MediaPipe on the BGR frame.
        Returns True if at least one hand is detected.
        """
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        
        timestamp_ms = (time.monotonic_ns() // 1_000_000) - self._start_time
        # Ensure timestamp is strictly increasing
        if hasattr(self, '_last_timestamp') and timestamp_ms <= self._last_timestamp:
            timestamp_ms = self._last_timestamp + 1
        self._last_timestamp = timestamp_ms
        
        try:
            self._results = self.detector.detect_for_video(mp_image, timestamp_ms)
        except Exception:
            self._results = None
        
        return self._results is not None and len(self._results.hand_landmarks) > 0

    def get_landmarks(
        self, frame: np.ndarray = None, hand_index: int = 0
    ) -> Optional[List[Tuple[float, float, float]]]:
        """
        Return list of 21 (x, y, z) normalised landmark tuples for hand_index.
        x, y are [0,1] fractions of frame width/height. z is depth estimate.
        Returns None if no hand detected.
        """
        if not self._results or not self._results.hand_landmarks:
            return None
        if hand_index >= len(self._results.hand_landmarks):
            return None

        lm_list = self._results.hand_landmarks[hand_index]
        return [(lm.x, lm.y, lm.z) for lm in lm_list]

    def get_pixel_landmarks(
        self, frame: np.ndarray, hand_index: int = 0
    ) -> Optional[List[Tuple[int, int]]]:
        """Return (px, py) pixel coordinates for each landmark."""
        raw = self.get_landmarks(frame, hand_index)
        if raw is None:
            return None
        h, w, _ = frame.shape
        return [(int(x * w), int(y * h)) for x, y, z in raw]

    def get_handedness(self, hand_index: int = 0) -> Optional[str]:
        """Return 'Left' or 'Right' for detected hand."""
        if not self._results or not self._results.handedness:
            return None
        if hand_index >= len(self._results.handedness):
            return None
        return self._results.handedness[hand_index][0].category_name

    def get_hand_scale(self, hand_index: int = 0) -> float:
        """
        Calculate scale factor (Euclidean distance between Wrist landmark 0 
        and Middle MCP landmark 9). Useful for scale-invariant gesture detection.
        """
        lms = self.get_landmarks(hand_index=hand_index)
        if not lms:
            return 1.0
        wrist = lms[0]
        middle_mcp = lms[9]
        return max(0.01, np.hypot(middle_mcp[0] - wrist[0], middle_mcp[1] - wrist[1]))

    def get_all_hands_data(self, frame: np.ndarray = None) -> List[dict]:
        """
        Return enriched data dictionaries for all detected hands.
        Suitable for JSON serialization over WebSockets.
        """
        if not self._results or not self._results.hand_landmarks:
            return []
        
        hands_data = []
        h, w = (frame.shape[:2]) if frame is not None else (480, 640)

        for i, lm_list in enumerate(self._results.hand_landmarks):
            landmarks = [(lm.x, lm.y, lm.z) for lm in lm_list]
            pixel_landmarks = [(int(lm.x * w), int(lm.y * h)) for lm in lm_list]
            handedness = self.get_handedness(i) or "Right"
            scale = self.get_hand_scale(i)
            
            hands_data.append({
                "index": i,
                "handedness": handedness,
                "scale": round(scale, 4),
                "landmarks": landmarks,
                "pixel_landmarks": pixel_landmarks,
            })
            
        return hands_data

    def count_hands(self) -> int:
        """How many hands are currently detected."""
        if not self._results or not self._results.hand_landmarks:
            return 0
        return len(self._results.hand_landmarks)

    # ── Drawing ───────────────────────────────────────────────────────────────

    def draw_landmarks(self, frame: np.ndarray, hand_index: int = 0) -> np.ndarray:
        """Draw neon cyber skeleton connections on frame in-place and return it."""
        pixel_landmarks = self.get_pixel_landmarks(frame, hand_index)
        if not pixel_landmarks:
            return frame

        handedness = self.get_handedness(hand_index) or "Hand"
        color_line = (255, 230, 0) if handedness == "Right" else (0, 245, 255) # Cyan vs Yellow
        color_joint = (255, 0, 128) # Magenta nodes

        # Draw connection lines
        for connection in HAND_CONNECTIONS:
            pt1 = pixel_landmarks[connection[0]]
            pt2 = pixel_landmarks[connection[1]]
            cv2.line(frame, pt1, pt2, color_line, 2, cv2.LINE_AA)
        
        # Draw joints
        for idx, pt in enumerate(pixel_landmarks):
            radius = 5 if idx in [4, 8, 12, 16, 20] else 3  # Fingertips larger
            cv2.circle(frame, pt, radius, color_joint, -1, cv2.LINE_AA)
            cv2.circle(frame, pt, radius + 2, (255, 255, 255), 1, cv2.LINE_AA)

        # Draw Handedness Badge
        wrist_pt = pixel_landmarks[0]
        badge_text = f"{handedness} #{hand_index+1}"
        cv2.putText(
            frame, badge_text, (wrist_pt[0] - 20, wrist_pt[1] + 25),
            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA
        )

        return frame

    def draw_all_hands(self, frame: np.ndarray) -> np.ndarray:
        """Draw landmarks for every detected hand."""
        count = self.count_hands()
        for i in range(count):
            self.draw_landmarks(frame, i)
        return frame

    # ── Geometry Helpers ──────────────────────────────────────────────────────

    @staticmethod
    def distance(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
        """Euclidean distance between two normalised points."""
        return np.hypot(p2[0] - p1[0], p2[1] - p1[1])

    @staticmethod
    def midpoint(
        p1: Tuple[float, float], p2: Tuple[float, float]
    ) -> Tuple[float, float]:
        return ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)

    def close(self):
        """Release MediaPipe resources."""
        if hasattr(self, 'detector') and self.detector:
            self.detector.close()

