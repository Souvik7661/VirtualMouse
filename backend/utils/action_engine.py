"""
action_engine.py — OS-level action dispatcher.

Translates high-level gesture actions (LEFT_CLICK, SCROLL, etc.)
into real pyautogui / pynput OS commands. Handles cooldowns so a
single gesture doesn't fire many times per second.
"""

import time
import pyautogui
from pynput.mouse import Button, Controller as MouseController
from pynput.keyboard import Controller as KeyboardController, Key
from typing import Tuple
import utils.config as cfg

# Safety: pyautogui won't throw if mouse hits screen edge
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0  # We manage timing ourselves


class ActionEngine:
    """Dispatch OS mouse/keyboard actions with cooldown protection."""

    def __init__(self):
        self._mouse = MouseController()
        self._keyboard = KeyboardController()
        self._last_action_time: dict = {}
        self._dragging = False
        self._last_click_time = 0.0
        self.scroll_sensitivity = cfg.SCROLL_SENSITIVITY
        self.click_cooldown = cfg.CLICK_COOLDOWN_MS / 1000.0
        self.double_click_interval = cfg.DOUBLE_CLICK_INTERVAL

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _cooldown_ok(self, action: str, delay: float = None) -> bool:
        """Return True if enough time has elapsed since last action of this type."""
        delay = delay or self.click_cooldown
        now = time.time()
        if now - self._last_action_time.get(action, 0) >= delay:
            self._last_action_time[action] = now
            return True
        return False

    # ── Mouse Movement ────────────────────────────────────────────────────────

    def move_cursor(self, x: int, y: int):
        """Absolute move to screen pixel (x, y)."""
        self._mouse.position = (x, y)

    def move_cursor_rel(self, dx: int, dy: int):
        """Relative move by (dx, dy) pixels."""
        self._mouse.move(dx, dy)

    # ── Clicks ────────────────────────────────────────────────────────────────

    def left_click(self):
        if self._cooldown_ok("left_click"):
            self._mouse.click(Button.left, 1)

    def right_click(self):
        if self._cooldown_ok("right_click"):
            self._mouse.click(Button.right, 1)

    def double_click(self):
        if self._cooldown_ok("double_click", self.double_click_interval):
            self._mouse.click(Button.left, 2)

    # ── Drag ─────────────────────────────────────────────────────────────────

    def start_drag(self):
        if not self._dragging:
            self._mouse.press(Button.left)
            self._dragging = True

    def stop_drag(self):
        if self._dragging:
            self._mouse.release(Button.left)
            self._dragging = False

    @property
    def is_dragging(self) -> bool:
        return self._dragging

    def scroll_up(self, amount: int = 1):
        self._mouse.scroll(0, amount * self.scroll_sensitivity)

    def scroll_down(self, amount: int = 1):
        self._mouse.scroll(0, -amount * self.scroll_sensitivity)

    def hscroll(self, amount: int):
        self._mouse.scroll(amount * self.scroll_sensitivity, 0)

    # ── Zoom ──────────────────────────────────────────────────────────────────
    
    def zoom_in(self):
        if self._cooldown_ok("zoom", 0.1):
            with self._keyboard.pressed(Key.cmd):
                self._keyboard.tap('+')

    def zoom_out(self):
        if self._cooldown_ok("zoom", 0.1):
            with self._keyboard.pressed(Key.cmd):
                self._keyboard.tap('-')

    # ── Keyboard ──────────────────────────────────────────────────────────────

    def type_key(self, key: str):
        """Type a single key or key-combo (e.g. 'a', 'enter', 'ctrl+c')."""
        if self._cooldown_ok(f"key_{key}", 0.1):
            key_map = {
                'backspace': Key.backspace,
                'enter': Key.enter,
                'space': Key.space,
            }
            k = key_map.get(key.lower(), key)
            self._keyboard.tap(k)

    def type_string(self, text: str, interval: float = 0.02):
        """Type a full string with inter-character delay."""
        if interval > 0:
            for char in text:
                self._keyboard.type(char)
                time.sleep(interval)
        else:
            self._keyboard.type(text)

    def hotkey(self, *keys):
        """Press a key combination, e.g. hotkey('ctrl', 'c')."""
        key_map = {
            'ctrl': Key.ctrl,
            'command': Key.cmd,
            'cmd': Key.cmd,
            'alt': Key.alt,
            'shift': Key.shift,
            'left': Key.left,
            'right': Key.right,
            'up': Key.up,
            'down': Key.down,
            'f11': Key.f11,
            'f4': Key.f4,
        }
        
        parsed_keys = []
        for k in keys:
            if isinstance(k, str):
                parsed_keys.append(key_map.get(k.lower(), k))
            else:
                parsed_keys.append(k)

        if not parsed_keys:
            return
            
        modifiers = parsed_keys[:-1]
        last_key = parsed_keys[-1]
        
        for mod in modifiers:
            self._keyboard.press(mod)
        
        self._keyboard.press(last_key)
        self._keyboard.release(last_key)
        
        for mod in reversed(modifiers):
            self._keyboard.release(mod)

    # ── Multi-Finger System Gestures ──────────────────────────────────────────

    def swipe_left(self):
        """Switch to right workspace/app (swiping left physically)."""
        if self._cooldown_ok("swipe", 1.0):
            self.hotkey('ctrl', 'right')

    def swipe_right(self):
        """Switch to left workspace/app (swiping right physically)."""
        if self._cooldown_ok("swipe", 1.0):
            self.hotkey('ctrl', 'left')

    def mission_control(self):
        """Four fingers up"""
        if self._cooldown_ok("sys_gesture", 1.0):
            self.hotkey('ctrl', 'up')
            
    def app_expose(self):
        """Four fingers down"""
        if self._cooldown_ok("sys_gesture", 1.0):
            self.hotkey('ctrl', 'down')
            
    def show_desktop(self):
        """Five fingers outward"""
        if self._cooldown_ok("sys_gesture", 1.0):
            self.hotkey('fn', 'f11')
            
    def launchpad(self):
        """Five fingers inward"""
        if self._cooldown_ok("sys_gesture", 1.0):
            self.hotkey('fn', 'f4')

    # ── System ────────────────────────────────────────────────────────────────

    def screenshot(self) -> "PIL.Image":
        return pyautogui.screenshot()

    def get_screen_size(self) -> Tuple[int, int]:
        return pyautogui.size()
