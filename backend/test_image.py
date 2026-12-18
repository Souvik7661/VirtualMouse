import cv2
import numpy as np
from utils.hand_tracker import HandTracker

tracker = HandTracker()
# create a dummy image (e.g., black frame)
frame = np.zeros((480, 640, 3), dtype=np.uint8)
# We can't really test the hand detection on a black frame because it won't detect a hand.
# But we can verify the initialization doesn't crash.
print("Tracker initialized successfully.")
