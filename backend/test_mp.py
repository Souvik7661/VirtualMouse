import cv2
import numpy as np
import time
from utils.hand_tracker import HandTracker
from utils.gesture_detector import GestureDetector
from modules.virtual_mouse import VirtualMouse, OneEuroFilter

print("=== JARVIS Engine Test Suite ===")

try:
    print("[1] Initializing HandTracker...")
    tracker = HandTracker(max_hands=2)
    print("✓ HandTracker initialized OK.")

    print("[2] Processing dummy frame...")
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    detected = tracker.process(frame)
    hands_data = tracker.get_all_hands_data(frame)
    print(f"✓ Process OK. Detected: {detected}, Hands count: {len(hands_data)}")

    print("[3] Testing GestureDetector...")
    det = GestureDetector()
    # Generate 21 dummy hand landmarks
    lms = [(0.5 + i * 0.01, 0.5 + i * 0.01, 0.0) for i in range(21)]
    gesture, states = det.classify(lms)
    print(f"✓ Classification OK: gesture={gesture}, states={states}")

    print("[4] Testing 1-Euro Filter...")
    euro = OneEuroFilter(freq=60.0)
    v1 = euro.filter(100.0, time.time())
    v2 = euro.filter(102.0, time.time() + 0.016)
    print(f"✓ 1-Euro Filter OK: output1={v1:.2f}, output2={v2:.2f}")

    print("[5] Testing VirtualMouse...")
    vm = VirtualMouse(screen_width=1920, screen_height=1080)
    status = vm.update(lms)
    print(f"✓ VirtualMouse OK: status={status}")

    tracker.close()
    print("\n=== ALL BACKEND TESTS PASSED CLEANLY ✓ ===")
except Exception as e:
    import traceback
    traceback.print_exc()
