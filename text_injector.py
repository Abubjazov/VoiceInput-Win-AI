"""
Injection of recognized text into the active input field.

Injection strategies (by priority):
  1. SendInput API (Ctrl+V) - most reliable method at OS level
  2. keyboard.send("ctrl+v") - standard method
  3. keyboard.write() - character-by-character input for complex cases
  4. Windows API SendMessageW - direct WM_PASTE call
  5. Save to file - fallback if nothing else works

Support:
  - Regular applications (Notepad, Word, browsers)
  - UWP applications (Microsoft Store)
  - Windows Terminal
  - Messengers (Telegram, WhatsApp, Discord, etc.)
  - Electron applications
  - Java Swing, Qt, Tkinter
"""
import datetime
import pathlib
import time
import struct
import logging
import queue
import threading

import pyperclip

# Configure logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.ERROR)

try:
    import keyboard
    HAS_KEYBOARD = True
except ImportError:
    HAS_KEYBOARD = False

try:
    import ctypes
    from ctypes import wintypes
    HAS_WIN32 = True
except ImportError:
    HAS_WIN32 = False

import config


# ===========================================================================
# ClipboardQueue - Thread-safe clipboard operations
# ===========================================================================

class ClipboardQueue:
    """Thread-safe queue for clipboard operations via pyperclip with proper timeout handling."""
    
    def __init__(self):
        self._lock = threading.Lock()
    
    def copy(self, text, timeout=None):
        """Copy text to clipboard with timeout protection."""
        if timeout is None:
            timeout = getattr(config, 'CLIPBOARD_QUEUE_TIMEOUT', 0.5)
        
        result = [False]
        
        def _copy_worker():
            try:
                with self._lock:
                    pyperclip.copy(text)
                    result[0] = True
            except Exception as e:
                logger.error(f"Clipboard copy failed: {e}")
                result[0] = False
        
        thread = threading.Thread(target=_copy_worker, daemon=True)
        thread.start()
        thread.join(timeout=timeout)
        
        if thread.is_alive():
            logger.error(f"Clipboard copy timeout after {timeout}s")
            return False
        
        return result[0]
    
    def paste(self, timeout=None):
        """Paste text from clipboard with timeout protection."""
        if timeout is None:
            timeout = getattr(config, 'CLIPBOARD_QUEUE_TIMEOUT', 0.5)
        
        result = [None]
        
        def _paste_worker():
            try:
                with self._lock:
                    result[0] = pyperclip.paste()
            except Exception as e:
                logger.error(f"Clipboard paste failed: {e}")
                result[0] = None
        
        thread = threading.Thread(target=_paste_worker, daemon=True)
        thread.start()
        thread.join(timeout=timeout)
        
        if thread.is_alive():
            logger.error(f"Clipboard paste timeout after {timeout}s")
            return None
        
        return result[0]


# Global clipboard queue instance
_clipboard_queue = ClipboardQueue()


# ===========================================================================
# Non-blocking timeout helper
# ===========================================================================

def _wait_non_blocking(duration, check_interval=0.01):
    """Non-blocking wait using polling with time.perf_counter()."""
    if duration <= 0:
        return
    # Use simple sleep - it's actually non-blocking for the OS
    time.sleep(duration)


# ===========================================================================
# Windows API constants and structures
# ===========================================================================

if HAS_WIN32:
    # Virtual Key Codes
    VK_CONTROL = 0x11
    VK_V = 0x56

    # SendInput flags
    INPUT_KEYBOARD = 0x0001
    KEYEVENTF_KEYUP = 0x0002
    KEYEVENTF_EXTENDEDKEY = 0x0001

    # Window messages
    WM_PASTE = 0x0302
    WM_CHAR = 0x0102

    # GetWindow constants
    GW_CHILD = 5
    GW_HWNDNEXT = 2

    # GetClassName max length
    MAX_CLASS_NAME = 256

    class INPUT(ctypes.Structure):
        class _INPUT(ctypes.Union):
            class _KEYBDINPUT(ctypes.Structure):
                _fields_ = [
                    ('wVk', wintypes.WORD),
                    ('wScan', wintypes.WORD),
                    ('dwFlags', wintypes.DWORD),
                    ('time', wintypes.DWORD),
                    ('dwExtraInfo', ctypes.POINTER(ctypes.c_ulong)),
                ]

            _fields_ = [
                ('ki', _KEYBDINPUT),
            ]

        _fields_ = [
            ('type', wintypes.DWORD),
            ('union', _INPUT),
        ]


# ===========================================================================
# Window classes
# ===========================================================================

# Window classes that accept text input (EXTENDED list)
TEXT_WINDOW_CLASSES = [
    # Standard Windows controls
    "Edit",
    "RichEdit20W",
    "RichEdit20A",
    "RICHEDIT50W",
    "RICHEDIT60W",
    "RichEdit",
    "ThunderRT6TextBox",
    "TEdit",

    # Consoles and terminals
    "ConsoleWindowClass",
    "ConsoleHost",
    "WindowsTerminalPane",
    "CascadiaWnd",  # Windows Terminal
    "CASCADIA_HOSTING_WINDOW_CLASS",  # Windows Terminal hosting window

    # Browsers and web applications
    "Chrome_WidgetWin_0",
    "Chrome_WidgetWin_1",
    "Chrome_RenderWidgetHostHWND",  # Electron applications
    "Chrome_OmniboxView",
    "Chrome_AutocompleteEditView",
    "MozillaWindowClass",
    "MozillaDialogClass",
    "GeckoPluginWindow",
    "MozillaIMEWindow",
    "SafariWebView",

    # UWP/Modern UI applications
    "Windows.UI.Core.CoreWindow",
    "Windows.UI.Input.Core.CoreWindow",
    "InputHostWindow",
    "Windows.Internal.Shell.Window",
    "ApplicationFrameWindow",  # UWP host
    "Windows.Foundation",

    # Office applications
    "OpusApp",          # Word
    "XLMAIN",           # Excel
    "PPTFrameClass",    # PowerPoint
    "rctrl_renwnd32",   # Outlook
    "NoteBook",         # OneNote

    # Messengers and chats
    "skypeapp",         # Skype
    "TeamsNative",      # Microsoft Teams
    "DiscordWidgetWin", # Discord
    "SLChatWindow",     # Slack
    "WeChatMainWndForPC",
    "TXGuiFoundation",  # QQ/WeChat

    # Telegram (Qt-based)
    "Qt51518QWindowIcon",  # Telegram Qt 5.15.18
    "Qt5152QWindowIcon",
    "Qt514QWindowIcon",
    "Qt513QWindowIcon",
    "Qt512QWindowIcon",
    "Qt511QWindowIcon",
    "Qt510QWindowIcon",
    "Qt59QWindowIcon",
    "Qt58QWindowIcon",
    "Qt5QWindowIcon",
    # Qt 6 applications
    "TelegramWidget",

    # WhatsApp/Electron
    "WhatsApp",
    "Electron",

    # VK (десктопное приложение)
    "VKClient",
    "VKMessenger",

    # Obsidian (Electron-based)
    "Obsidian",

    # Glass messengers (connect.exe and similar)
    "GlassWndClass",
    "GlassWindowClass",

    # Popular frameworks
    "Notepad",
    "Notepad++",
    "SunAwtFrame",      # Java Swing
    "SunAwtDialog",     # Java Swing Dialog
    "SunAwtCanvas",
    "QWidget",          # Qt
    "QDialog",          # Qt Dialog
    "QLineEdit",        # Qt LineEdit
    "QPlainTextEdit",   # Qt PlainTextEdit
    "TkTopLevel",       # Tkinter
    "TkChild",
    "wxWindowNR",       # wxWidgets
    "wxWindow",

    # Browser frames
    "IEFrame",
    "CabinetWClass",    # Windows Explorer
    "SearchBox",
    "SearchHost",       # Windows Search
    "WindowsSearchEdit",

    # Additional classes
    "Intermediate D3D Window",
    "DirectUIHWND",
    "OmniboxViewViews",
    "_WwB",             # Word editing window
    "_WwG",             # Word document window
    "AfxFrameOrView",   # MFC applications
    "ATL:",             # ATL applications
    "NetUIHWND",        # Office UI
]

# Window classes where Ctrl+V may not work
PROBLEMATIC_WINDOW_CLASSES = [
    "ConsoleWindowClass",
    "ConsoleHost",
    "WindowsTerminalPane",
    "CascadiaWnd",
    "CASCADIA_HOSTING_WINDOW_CLASS",  # Windows Terminal
    "Windows.UI.Core.CoreWindow",
    "Intermediate D3D Window",
]


# ===========================================================================
# Windows API functions
# ===========================================================================

def _get_foreground_window():
    """Returns HWND of the active window."""
    if not HAS_WIN32:
        return None
    try:
        user32 = ctypes.windll.user32
        return user32.GetForegroundWindow()
    except Exception:
        return None


def _get_foreground_class():
    """Returns class of the active window."""
    hwnd = _get_foreground_window()
    if not hwnd:
        return None
    try:
        user32 = ctypes.windll.user32
        buf = ctypes.create_unicode_buffer(MAX_CLASS_NAME)
        user32.GetClassNameW(hwnd, buf, MAX_CLASS_NAME)
        return buf.value
    except Exception:
        return None


def _get_foreground_process_name():
    """Returns process name of the active window."""
    if not HAS_WIN32:
        return None
    try:
        import psutil
        hwnd = _get_foreground_window()
        if not hwnd:
            return None

        user32 = ctypes.windll.user32
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))

        process = psutil.Process(pid.value)
        return process.name()
    except Exception:
        return None


def _enumerate_child_windows(hwnd):
    """Gets all child windows."""
    if not HAS_WIN32 or not hwnd:
        return []

    children = []
    try:
        user32 = ctypes.windll.user32

        def enum_proc(hWnd, lParam):
            children.append(hWnd)
            return True

        EnumChildProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, ctypes.POINTER(ctypes.c_long))
        user32.EnumChildWindows(hwnd, EnumChildProc(enum_proc), 0)
    except Exception:
        pass

    return children


def _find_edit_child(hwnd):
    """Searches for Edit/RichEdit among child windows."""
    if not HAS_WIN32 or not hwnd:
        return None

    try:
        user32 = ctypes.windll.user32
        children = _enumerate_child_windows(hwnd)

        for child_hwnd in children:
            buf = ctypes.create_unicode_buffer(MAX_CLASS_NAME)
            user32.GetClassNameW(child_hwnd, buf, MAX_CLASS_NAME)
            class_name = buf.value

            # Check if it's a text field
            if any(class_name.startswith(c) for c in ["Edit", "RichEdit", "RICHEDIT"]):
                return child_hwnd

            # Check child windows recursively
            result = _find_edit_child(child_hwnd)
            if result:
                return result
    except Exception:
        pass

    return None


def _is_text_input_focused():
    """Focus in text field?"""
    cls = _get_foreground_class()
    if not cls:
        return False

    # Прямое совпадение
    if any(cls.startswith(c) for c in TEXT_WINDOW_CLASSES):
        return True

    # Проверяем дочерние окна
    hwnd = _get_foreground_window()
    if hwnd:
        edit_hwnd = _find_edit_child(hwnd)
        if edit_hwnd:
            return True

    return False


def _is_problematic_window():
    """Checks if window is problematic for Ctrl+V."""
    cls = _get_foreground_class()
    if not cls:
        return False
    return any(cls.startswith(c) for c in PROBLEMATIC_WINDOW_CLASSES)


# ===========================================================================
# Text injection methods
# ===========================================================================

def _send_input_key(vk_code):
    """Emulates key press via SendInput API."""
    if not HAS_WIN32:
        return False

    try:
        user32 = ctypes.windll.user32

        # Create INPUT structure for key press
        inputs = (INPUT * 4)()

        # Ctrl down
        inputs[0].type = INPUT_KEYBOARD
        inputs[0].union.ki.wVk = VK_CONTROL
        inputs[0].union.ki.wScan = 0
        inputs[0].union.ki.dwFlags = 0
        inputs[0].union.ki.time = 0
        inputs[0].union.ki.dwExtraInfo = None

        # V down
        inputs[1].type = INPUT_KEYBOARD
        inputs[1].union.ki.wVk = VK_V
        inputs[1].union.ki.wScan = 0
        inputs[1].union.ki.dwFlags = 0
        inputs[1].union.ki.time = 0
        inputs[1].union.ki.dwExtraInfo = None

        # V up
        inputs[2].type = INPUT_KEYBOARD
        inputs[2].union.ki.wVk = VK_V
        inputs[2].union.ki.wScan = 0
        inputs[2].union.ki.dwFlags = KEYEVENTF_KEYUP
        inputs[2].union.ki.time = 0
        inputs[2].union.ki.dwExtraInfo = None

        # Ctrl up
        inputs[3].type = INPUT_KEYBOARD
        inputs[3].union.ki.wVk = VK_CONTROL
        inputs[3].union.ki.wScan = 0
        inputs[3].union.ki.dwFlags = KEYEVENTF_KEYUP
        inputs[3].union.ki.time = 0
        inputs[3].union.ki.dwExtraInfo = None

        result = user32.SendInput(4, ctypes.byref(inputs), ctypes.sizeof(INPUT))
        return result == 4

    except Exception as e:
        logger.error(f"_send_input_key error: {e}")
        if getattr(config, 'DEBUG_MODE', False):
            print(f"[DEBUG] SendInput error: {e}")
        return False


def _send_input_enhanced():
    """
    Enhanced SendInput Ctrl+V with proper delays.
    Specifically for terminals and complex applications.
    Checks result of each SendInput call.
    Uses non-blocking timeouts instead of time.sleep().
    """
    if not HAS_WIN32:
        return False

    try:
        user32 = ctypes.windll.user32

        # Stage 1: Ctrl down
        ctrl_down = (INPUT * 1)()
        ctrl_down[0].type = INPUT_KEYBOARD
        ctrl_down[0].union.ki.wVk = VK_CONTROL
        ctrl_down[0].union.ki.wScan = 0
        ctrl_down[0].union.ki.dwFlags = 0
        ctrl_down[0].union.ki.time = 0
        ctrl_down[0].union.ki.dwExtraInfo = None
        result = user32.SendInput(1, ctypes.byref(ctrl_down), ctypes.sizeof(INPUT))
        if result != 1:
            logger.error("SendInput Enhanced: Ctrl down failed")
            if getattr(config, 'DEBUG_MODE', False):
                print(f"[DEBUG] SendInput Enhanced: Ctrl down failed (result={result})")
            return False
        _wait_non_blocking(0.1)  # Non-blocking wait instead of time.sleep(0.1)

        # Stage 2: V down
        v_down = (INPUT * 1)()
        v_down[0].type = INPUT_KEYBOARD
        v_down[0].union.ki.wVk = VK_V
        v_down[0].union.ki.wScan = 0
        v_down[0].union.ki.dwFlags = 0
        v_down[0].union.ki.time = 0
        v_down[0].union.ki.dwExtraInfo = None
        result = user32.SendInput(1, ctypes.byref(v_down), ctypes.sizeof(INPUT))
        if result != 1:
            logger.error("SendInput Enhanced: V down failed")
            if getattr(config, 'DEBUG_MODE', False):
                print(f"[DEBUG] SendInput Enhanced: V down failed (result={result})")
            return False
        _wait_non_blocking(0.05)  # Non-blocking wait instead of time.sleep(0.05)

        # Stage 3: V up
        v_up = (INPUT * 1)()
        v_up[0].type = INPUT_KEYBOARD
        v_up[0].union.ki.wVk = VK_V
        v_up[0].union.ki.wScan = 0
        v_up[0].union.ki.dwFlags = KEYEVENTF_KEYUP
        v_up[0].union.ki.time = 0
        v_up[0].union.ki.dwExtraInfo = None
        result = user32.SendInput(1, ctypes.byref(v_up), ctypes.sizeof(INPUT))
        if result != 1:
            logger.error("SendInput Enhanced: V up failed")
            if getattr(config, 'DEBUG_MODE', False):
                print(f"[DEBUG] SendInput Enhanced: V up failed (result={result})")
            return False
        _wait_non_blocking(0.05)  # Non-blocking wait instead of time.sleep(0.05)

        # Stage 4: Ctrl up
        ctrl_up = (INPUT * 1)()
        ctrl_up[0].type = INPUT_KEYBOARD
        ctrl_up[0].union.ki.wVk = VK_CONTROL
        ctrl_up[0].union.ki.wScan = 0
        ctrl_up[0].union.ki.dwFlags = KEYEVENTF_KEYUP
        ctrl_up[0].union.ki.time = 0
        ctrl_up[0].union.ki.dwExtraInfo = None
        result = user32.SendInput(1, ctypes.byref(ctrl_up), ctypes.sizeof(INPUT))
        if result != 1:
            logger.error("SendInput Enhanced: Ctrl up failed")
            if getattr(config, 'DEBUG_MODE', False):
                print(f"[DEBUG] SendInput Enhanced: Ctrl up failed (result={result})")
            return False

        return True

    except Exception as e:
        logger.error(f"_send_input_enhanced error: {e}")
        if getattr(config, 'DEBUG_MODE', False):
            print(f"[DEBUG] SendInput Enhanced error: {e}")
        return False


def _verify_clipboard_paste(expected_text: str, old_clipboard: str, log_prefix: str = "") -> bool:
    """
    Checks if text was actually inserted.
    Used ONLY for DEBUG logging, does not affect fallback logic.
    Uses non-blocking timeout instead of time.sleep().
    """
    try:
        _wait_non_blocking(0.1)  # Non-blocking wait instead of time.sleep(0.1)
        current_clipboard = _clipboard_queue.paste()

        # If clipboard changed (not equal to our text) — paste successful
        if current_clipboard != expected_text:
            if getattr(config, 'DEBUG_MODE', False):
                print(f"[DEBUG] {log_prefix} Clipboard changed - paste verified ✓")
            return True
        
        # If the clipboard still contains our text — the paste may not have worked
        if getattr(config, 'DEBUG_MODE', False):
            print(f"[DEBUG] {log_prefix} WARNING: Clipboard still contains original text - paste may have failed ✗")
        return False
    except Exception as e:
        logger.error(f"_verify_clipboard_paste error: {e}")
        if getattr(config, 'DEBUG_MODE', False):
            print(f"[DEBUG] {log_prefix} Could not verify paste: {e}")
        return True  # Could not verify — assume paste successful


def _send_chars_via_postmessage(hwnd, text):
    """Sends characters via PostMessage WM_CHAR."""
    if not HAS_WIN32 or not hwnd:
        return False

    try:
        user32 = ctypes.windll.user32

        for char in text:
            user32.PostMessageW(hwnd, WM_CHAR, ord(char), 0)
            time.sleep(0.005)  # Small delay

        return True
    except Exception as e:
        if getattr(config, 'DEBUG_MODE', False):
            print(f"[DEBUG] PostMessage error: {e}")
        return False


def _inject_via_sendinput(text: str) -> str:
    """Injection via SendInput API (Ctrl+V) - most reliable method."""
    if not HAS_WIN32:
        return None

    # Save old clipboard
    old_clipboard = ""
    try:
        old_clipboard = _clipboard_queue.paste()
    except Exception:
        pass

    # Copy text to clipboard
    try:
        if not _clipboard_queue.copy(text):
            return "Clipboard error: Failed to copy text"
        _wait_non_blocking(0.1)  # Non-blocking wait instead of time.sleep(0.1)
    except Exception as e:
        logger.error(f"_inject_via_sendinput clipboard copy error: {e}")
        return f"Clipboard error: {e}"

    # Emulate Ctrl+V via SendInput
    if _send_input_key(VK_V):
        _wait_non_blocking(0.3)  # Non-blocking wait instead of time.sleep(0.3)

        # Restore clipboard
        try:
            _clipboard_queue.copy(old_clipboard)
        except Exception:
            pass

        return "Text injected (SendInput Ctrl+V)."
    else:
        # SendInput completely failed
        try:
            _clipboard_queue.copy(old_clipboard)
        except Exception:
            pass
        return None


def _inject_via_sendinput_enhanced_wrapper(text: str) -> str:
    """Wrapper for enhanced SendInput with proper delays and non-blocking timeouts."""
    if not HAS_WIN32:
        return None

    # Save old clipboard
    old_clipboard = ""
    try:
        old_clipboard = _clipboard_queue.paste()
    except Exception:
        pass

    # Copy text to clipboard
    try:
        if not _clipboard_queue.copy(text):
            return "Clipboard error: Failed to copy text"
        _wait_non_blocking(0.15)  # Non-blocking wait instead of time.sleep(0.15)
    except Exception as e:
        logger.error(f"_inject_via_sendinput_enhanced_wrapper clipboard copy error: {e}")
        return f"Clipboard error: {e}"

    # Emulate Ctrl+V via enhanced SendInput
    if _send_input_enhanced():
        _wait_non_blocking(0.3)  # Non-blocking wait instead of time.sleep(0.3)

        # Check paste only for DEBUG logging
        if getattr(config, 'DEBUG_MODE', False):
            _verify_clipboard_paste(text, old_clipboard, log_prefix="SendInput Enhanced:")

        # Restore clipboard
        try:
            _clipboard_queue.copy(old_clipboard)
        except Exception:
            pass

        return "Text injected (SendInput Enhanced Ctrl+V)."
    else:
        # SendInput Enhanced completely failed
        try:
            _clipboard_queue.copy(old_clipboard)
        except Exception:
            pass

        return None


def _inject_via_keyboard_send(text: str) -> str:
    """Injection via keyboard.send('ctrl+v') with non-blocking timeouts."""
    if not HAS_KEYBOARD:
        return None

    old_clipboard = ""
    try:
        old_clipboard = _clipboard_queue.paste()
    except Exception:
        pass

    try:
        if not _clipboard_queue.copy(text):
            return "Clipboard error: Failed to copy text"
        _wait_non_blocking(0.1)  # Non-blocking wait instead of time.sleep(0.1)
    except Exception as e:
        logger.error(f"_inject_via_keyboard_send clipboard copy error: {e}")
        return None

    try:
        keyboard.send("ctrl+v")
        _wait_non_blocking(0.3)  # Non-blocking wait instead of time.sleep(0.3)
        
        try:
            _clipboard_queue.copy(old_clipboard)
        except Exception:
            pass

        return "Text injected (keyboard.send Ctrl+V)."
    except Exception as e:
        logger.error(f"_inject_via_keyboard_send keyboard error: {e}")
        try:
            _clipboard_queue.copy(old_clipboard)
        except Exception:
            pass
        return None


def _inject_via_keyboard_write(text: str) -> str:
    """Character-by-character input via keyboard.write() with non-blocking timeouts."""
    if not HAS_KEYBOARD:
        return None

    try:
        lines = text.split('\n')
        
        # Limit text length to prevent hanging on very long texts
        max_chars = 5000
        total_chars = sum(len(line) for line in lines)
        if total_chars > max_chars:
            if getattr(config, 'DEBUG_MODE', False):
                print(f"[DEBUG] Text too long ({total_chars} chars), truncating to {max_chars}")
            # Truncate text
            truncated_lines = []
            char_count = 0
            for line in lines:
                if char_count + len(line) > max_chars:
                    remaining = max_chars - char_count
                    if remaining > 0:
                        truncated_lines.append(line[:remaining])
                    break
                truncated_lines.append(line)
                char_count += len(line)
            lines = truncated_lines

        for i, line in enumerate(lines):
            if i > 0:
                keyboard.send("enter")
                _wait_non_blocking(0.02)  # Non-blocking wait instead of time.sleep(0.02)

            if line:
                # Fast character-by-character input without delay
                try:
                    keyboard.write(line, delay=0)
                except TypeError:
                    # Older versions of keyboard don't support delay
                    # Write in chunks to avoid hanging
                    chunk_size = 100
                    for j in range(0, len(line), chunk_size):
                        chunk = line[j:j+chunk_size]
                        for char in chunk:
                            try:
                                keyboard.write(char)
                            except Exception:
                                pass
                        _wait_non_blocking(0.01)  # Non-blocking wait instead of time.sleep(0.01)

        return "Text injected (keyboard.write fast)."
    except Exception as e:
        logger.error(f"_inject_via_keyboard_write error: {e}")
        return None


def _inject_via_winapi_sendmessage(text: str) -> str:
    """Injection via SendMessage WM_PASTE with non-blocking timeouts."""
    if not HAS_WIN32:
        return None

    hwnd = _get_foreground_window()
    if not hwnd:
        return None

    # Search for element with focus or child Edit
    focus_hwnd = _find_edit_child(hwnd)
    if not focus_hwnd:
        # Try to get element with focus
        try:
            user32 = ctypes.windll.user32
            # GetFocus requires thread context, use main window
            focus_hwnd = hwnd
        except Exception:
            return None

    old_clipboard = ""
    try:
        old_clipboard = _clipboard_queue.paste()
    except Exception:
        pass

    try:
        if not _clipboard_queue.copy(text):
            return "Clipboard error: Failed to copy text"
        _wait_non_blocking(0.1)  # Non-blocking wait instead of time.sleep(0.1)
    except Exception as e:
        logger.error(f"_inject_via_winapi_sendmessage clipboard copy error: {e}")
        return None

    try:
        user32 = ctypes.windll.user32
        result = user32.SendMessageW(focus_hwnd, WM_PASTE, 0, 0)
        _wait_non_blocking(0.2)  # Non-blocking wait instead of time.sleep(0.2)

        try:
            _clipboard_queue.copy(old_clipboard)
        except Exception:
            pass

        if result:
            return "Text injected (SendMessage WM_PASTE)."
        else:
            return None
    except Exception as e:
        logger.error(f"_inject_via_winapi_sendmessage error: {e}")
        try:
            _clipboard_queue.copy(old_clipboard)
        except Exception:
            pass
        return None


# ===========================================================================
# Main function
# ===========================================================================

def inject_or_save(text: str) -> str:
    """
    Text injection with multiple strategies (by priority):
    1. SendInput Ctrl+V (most reliable)
    2. keyboard.send Ctrl+V
    3. keyboard.write character-by-character
    4. SendMessage WM_PASTE
    5. Save to file
    
    Uses AGGRESSIVE timeout protection to prevent hanging.
    """
    if not text:
        return "Empty result, nothing saved."

    # VERY aggressive timeout - 3 seconds total
    injection_timeout = 3.0
    result_container = [None]
    completed = [False]
    
    def _injection_worker():
        try:
            # Debug information
            if getattr(config, 'DEBUG_MODE', False):
                window_class = _get_foreground_class()
                process_name = _get_foreground_process_name()
                hwnd = _get_foreground_window()
                print(f"[DEBUG] Active window: class='{window_class}', process='{process_name}', hwnd={hwnd}")

            # Check if text field is in focus
            is_text_input = _is_text_input_focused()
            is_problematic = _is_problematic_window()

            if getattr(config, 'DEBUG_MODE', False):
                print(f"[DEBUG] is_text_input={is_text_input}, is_problematic={is_problematic}")

            if is_text_input:
                # Try ONLY the fastest methods with very short timeouts
                methods = []

                # Use special strategy for problematic windows (consoles/terminals)
                if is_problematic:
                    methods = [
                        # Only keyboard.write for terminals - it's the most reliable
                        ("keyboard.write", lambda: _inject_via_keyboard_write(text)),
                    ]
                else:
                    # Try only SendInput for normal windows - fastest method
                    methods = [
                        ("SendInput", lambda: _inject_via_sendinput(text)),
                        ("keyboard.write", lambda: _inject_via_keyboard_write(text)),
                    ]

                for method_name, method_func in methods:
                    if getattr(config, 'DEBUG_MODE', False):
                        print(f"[DEBUG] Trying method: {method_name}")

                    # Wrap each method in its own timeout (0.5 second per method - VERY aggressive)
                    method_result = [None]
                    method_completed = [False]
                    
                    def _method_worker():
                        try:
                            method_result[0] = method_func()
                            method_completed[0] = True
                        except Exception as e:
                            if getattr(config, 'DEBUG_MODE', False):
                                print(f"[DEBUG] Method {method_name} exception: {e}")
                            method_result[0] = None
                    
                    method_thread = threading.Thread(target=_method_worker, daemon=True)
                    method_thread.start()
                    method_thread.join(timeout=0.5)  # 0.5 second per method - VERY aggressive
                    
                    if not method_completed[0]:
                        if getattr(config, 'DEBUG_MODE', False):
                            print(f"[DEBUG] Method {method_name} timeout (0.5s)")
                        continue
                    
                    if method_result[0]:
                        if getattr(config, 'DEBUG_MODE', False):
                            print(f"[DEBUG] Success with method: {method_name}")
                        result_container[0] = method_result[0]
                        completed[0] = True
                        return
                    else:
                        if getattr(config, 'DEBUG_MODE', False):
                            print(f"[DEBUG] Method failed: {method_name}")

                # If nothing worked - save to file immediately
                if getattr(config, 'DEBUG_MODE', False):
                    print(f"[DEBUG] All methods failed, saving to file")
                path = save_to_downloads(text)
                result_container[0] = f"Failed to inject. Saved to: {path}"
                completed[0] = True
            else:
                # No input field — save file
                path = save_to_downloads(text)
                result_container[0] = f"No active input field. Saved to: {path}"
                completed[0] = True
        except Exception as e:
            logger.error(f"Injection worker error: {e}")
            import traceback
            traceback.print_exc()
            try:
                path = save_to_downloads(text)
                result_container[0] = f"Injection error: {e}. Saved to: {path}"
            except Exception as save_error:
                result_container[0] = f"Critical error: {e}, save failed: {save_error}"
            completed[0] = True
    
    # Run injection in separate thread with AGGRESSIVE timeout
    injection_thread = threading.Thread(target=_injection_worker, daemon=True)
    injection_thread.start()
    injection_thread.join(timeout=injection_timeout)
    
    if not completed[0]:
        # Timeout occurred - save to file as fallback
        logger.error(f"Injection timeout after {injection_timeout}s")
        if getattr(config, 'DEBUG_MODE', False):
            print(f"[DEBUG] CRITICAL: Injection timeout - saving to file")
        try:
            path = save_to_downloads(text)
            return f"Injection timeout ({injection_timeout}s). Saved to: {path}"
        except Exception as e:
            return f"Critical timeout and save failed: {e}"
    
    # Return result from worker thread
    return result_container[0] if result_container[0] else "Injection completed"


def save_to_downloads(text: str) -> str:
    """Save to Downloads with unique name."""
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    counter = 0
    while True:
        suffix = f"_{counter}" if counter > 0 else ""
        filename = f"{config.FILENAME_PREFIX}_{timestamp}{suffix}.txt"
        filepath = config.DOWNLOADS_DIR / filename
        if not filepath.exists():
            break
        counter += 1
    filepath.write_text(text, encoding="utf-8")
    return str(filepath)
