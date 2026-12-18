"""
voice_assistant.py — Module C: JARVIS-like Voice Assistant

Continuously listens in a background thread.
Transcribes speech → matches intents → executes OS commands.
Emits events to a callback for WebSocket broadcasting.
"""

import threading
import subprocess
import webbrowser
import time
import re
import os
from typing import Callable, Optional

import speech_recognition as sr
import pyttsx3

import utils.config as cfg
from utils.action_engine import ActionEngine


# ── Intent Definitions ───────────────────────────────────────────────────────

INTENTS = [
    # (pattern, handler_name)
    (r"open (chrome|firefox|safari|brave|edge|terminal|finder|calculator|spotify|vscode|code)", "open_app"),
    (r"search (for |on youtube |on google )?(.*)", "web_search"),
    (r"(play|pause) music",                         "media_control"),
    (r"(volume up|increase volume|louder)",          "volume_up"),
    (r"(volume down|decrease volume|quieter|mute)",  "volume_down"),
    (r"take (a )?screenshot",                        "take_screenshot"),
    (r"(close|quit|exit) (window|app|application)",  "close_window"),
    (r"switch (window|tab|app)",                     "switch_window"),
    (r"(scroll up|go up)",                           "voice_scroll_up"),
    (r"(scroll down|go down)",                       "voice_scroll_down"),
    (r"(lock|sleep) (screen|computer|pc)",           "lock_screen"),
    (r"what time is it|current time",                "tell_time"),
    (r"what('s| is) today('s)? date",                "tell_date"),
    (r"hello|hi jarvis|hey jarvis",                  "greet"),
    (r"(stop|exit|quit) (listening|assistant)",      "stop_listening"),
    (r"help|what can you do",                        "help_info"),
]


class VoiceAssistant:
    """
    Background-threaded voice assistant.

    Usage:
        va = VoiceAssistant(event_callback=my_ws_broadcast)
        va.start()
        # ... later ...
        va.stop()
    """

    def __init__(self, event_callback: Optional[Callable[[dict], None]] = None):
        self._callback = event_callback
        self._recognizer = sr.Recognizer()
        self._recognizer.energy_threshold = cfg.VOICE_ENERGY_THRESHOLD
        self._recognizer.dynamic_energy_threshold = True

        self._tts = pyttsx3.init()
        self._tts.setProperty("rate", cfg.VOICE_TTS_RATE)
        self._tts.setProperty("volume", cfg.VOICE_TTS_VOLUME)

        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._mic_available = self._check_mic()

        self.last_command: str = ""
        self.last_response: str = ""
        self.command_history: list = []
        self._engine = ActionEngine()

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def _check_mic(self) -> bool:
        try:
            with sr.Microphone() as _:
                return True
        except Exception:
            return False

    def start(self):
        if not self._mic_available:
            self._emit({"type": "voice_error", "message": "No microphone detected."})
            return
        self._running = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()
        self._emit({"type": "voice_status", "status": "listening"})

    def stop(self):
        self._running = False
        self._emit({"type": "voice_status", "status": "stopped"})

    # ── Listening Loop ────────────────────────────────────────────────────────

    def _listen_loop(self):
        with sr.Microphone() as source:
            self._recognizer.adjust_for_ambient_noise(source, duration=1)
            while self._running:
                try:
                    audio = self._recognizer.listen(
                        source,
                        timeout=cfg.VOICE_TIMEOUT_SEC,
                        phrase_time_limit=8,
                    )
                    text = self._recognizer.recognize_google(
                        audio, language=cfg.VOICE_LANGUAGE
                    ).lower()
                    self._process_command(text)
                except sr.WaitTimeoutError:
                    pass   # No speech detected, loop again
                except sr.UnknownValueError:
                    pass   # Speech not understood
                except sr.RequestError as e:
                    self._emit({"type": "voice_error", "message": str(e)})
                    time.sleep(2)
                except Exception as e:
                    self._emit({"type": "voice_error", "message": str(e)})

    # ── Intent Matching ───────────────────────────────────────────────────────

    def _process_command(self, text: str):
        self.last_command = text
        self.command_history.append({"time": time.time(), "text": text})
        self._emit({"type": "voice_command", "text": text})

        for pattern, handler in INTENTS:
            m = re.search(pattern, text, re.IGNORECASE)
            if m:
                getattr(self, f"_handle_{handler}")(m, text)
                return

        # No intent matched
        self._speak(f"I heard: {text}. I'm not sure how to help with that.")
        self._emit({"type": "voice_response", "text": "Command not recognised."})

    # ── Intent Handlers ───────────────────────────────────────────────────────

    def _handle_open_app(self, match, text: str):
        app = match.group(1).lower()
        app_map = {
            "chrome":      "open -a 'Google Chrome'",
            "firefox":     "open -a Firefox",
            "safari":      "open -a Safari",
            "brave":       "open -a Brave",
            "terminal":    "open -a Terminal",
            "finder":      "open -a Finder",
            "calculator":  "open -a Calculator",
            "spotify":     "open -a Spotify",
            "vscode":      "open -a 'Visual Studio Code'",
            "code":        "open -a 'Visual Studio Code'",
        }
        cmd = app_map.get(app)
        if cmd:
            subprocess.Popen(cmd, shell=True)
            self._speak(f"Opening {app}.")
            self._emit({"type": "voice_response", "text": f"Opening {app}"})
        else:
            self._speak(f"I can't find {app}.")

    def _handle_web_search(self, match, text: str):
        query = match.group(match.lastindex or 1)
        if "youtube" in text:
            url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
        else:
            url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
        webbrowser.open(url)
        self._speak(f"Searching for {query}.")
        self._emit({"type": "voice_response", "text": f"Searching: {query}"})

    def _handle_media_control(self, match, text: str):
        action = "pause" if "pause" in text else "play"
        subprocess.Popen(f"osascript -e 'tell application \"Spotify\" to {action}'", shell=True)
        self._speak(f"{action.capitalize()}ing music.")

    def _handle_volume_up(self, match, text: str):
        subprocess.Popen("osascript -e 'set volume output volume (output volume of (get volume settings) + 10)'", shell=True)
        self._speak("Volume increased.")
        self._emit({"type": "voice_response", "text": "Volume up"})

    def _handle_volume_down(self, match, text: str):
        subprocess.Popen("osascript -e 'set volume output volume (output volume of (get volume settings) - 10)'", shell=True)
        self._speak("Volume decreased.")
        self._emit({"type": "voice_response", "text": "Volume down"})

    def _handle_take_screenshot(self, match, text: str):
        ts = int(time.time())
        path = os.path.expanduser(f"~/Desktop/screenshot_{ts}.png")
        subprocess.Popen(f"screencapture -x {path}", shell=True)
        self._speak("Screenshot taken and saved to Desktop.")
        self._emit({"type": "voice_response", "text": f"Screenshot saved: {path}"})

    def _handle_close_window(self, match, text: str):
        self._engine.hotkey("command", "w")
        self._speak("Closing window.")

    def _handle_switch_window(self, match, text: str):
        self._engine.hotkey("command", "tab")
        self._speak("Switching window.")

    def _handle_voice_scroll_up(self, match, text: str):
        self._engine.scroll_up(5)
        self._speak("Scrolling up.")

    def _handle_voice_scroll_down(self, match, text: str):
        self._engine.scroll_down(5)
        self._speak("Scrolling down.")

    def _handle_lock_screen(self, match, text: str):
        subprocess.Popen("pmset displaysleepnow", shell=True)
        self._speak("Locking screen.")

    def _handle_tell_time(self, match, text: str):
        from datetime import datetime
        t = datetime.now().strftime("%I:%M %p")
        self._speak(f"It is {t}.")
        self._emit({"type": "voice_response", "text": f"Time: {t}"})

    def _handle_tell_date(self, match, text: str):
        from datetime import datetime
        d = datetime.now().strftime("%A, %B %d, %Y")
        self._speak(f"Today is {d}.")
        self._emit({"type": "voice_response", "text": f"Date: {d}"})

    def _handle_greet(self, match, text: str):
        self._speak("Hello! I'm JARVIS, your AI assistant. How can I help?")

    def _handle_stop_listening(self, match, text: str):
        self._speak("Stopping voice assistant. Goodbye.")
        self.stop()

    def _handle_help_info(self, match, text: str):
        msg = (
            "I can open apps, search the web, control volume, "
            "take screenshots, scroll, and more. Just say a command!"
        )
        self._speak(msg)
        self._emit({"type": "voice_response", "text": msg})

    # ── TTS & Events ─────────────────────────────────────────────────────────

    def _speak(self, text: str):
        self.last_response = text
        try:
            self._tts.say(text)
            self._tts.runAndWait()
        except Exception:
            pass   # TTS can fail on some systems

    def _emit(self, data: dict):
        if self._callback:
            try:
                self._callback(data)
            except Exception:
                pass

    def get_status(self) -> dict:
        return {
            "running": self._running,
            "last_command": self.last_command,
            "last_response": self.last_response,
            "history": self.command_history[-20:],
        }
