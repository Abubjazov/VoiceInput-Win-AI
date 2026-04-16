"""
Global hotkey manager for Windows.
Uses the keyboard library for capturing hotkeys over all windows.

Logic: each Alt+Q press toggles state.
"""
import time
import threading
from typing import Callable

import keyboard


class HotKeyManager:
    """
    Manages the global hotkey (default: alt+q).
    Calls callback() on each press.
    """

    def __init__(self, callback: Callable):
        self.callback = callback
        self._hotkey_id = None

    def start(self, key: str = "alt+q"):
        """Start listening for global hotkey."""
        self._hotkey_id = keyboard.add_hotkey(
            key,
            self.callback,
            suppress=False,  # Don't suppress — let keys pass through
            trigger_on_release=False,
        )
        print(f"Hotkey '{key}' registered.")

        # Give the keyboard library time to fully initialize
        time.sleep(0.3)

    def stop(self):
        """Stop listening for hotkeys."""
        if self._hotkey_id is not None:
            keyboard.remove_hotkey(self._hotkey_id)
            self._hotkey_id = None
        print("Hotkey removed.")
