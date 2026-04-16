"""
VoiceInput — voice input application for Windows.

Works in the system tray, responds to Alt+Q (toggle):
  1st Alt+Q press → start recording + show overlay
  2nd Alt+Q press → stop recording → transcribe → inject text
"""
import sys
import os
import threading
import datetime
import time

# Добавляем директорию проекта в path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config
import settings
from recorder import MicrophoneRecorder
from transcriber import Transcriber
from text_injector import inject_or_save


def _hide_console_window():
    """Hide the console window."""
    try:
        import ctypes
        SW_HIDE = 0
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, SW_HIDE)
    except Exception:
        pass  # Не критично — окно останется видимым


# --- Single instance lock ---
_mutex = None


def _acquire_singleton_mutex():
    """Check if the application is already running."""
    global _mutex
    try:
        import win32event
        import win32api
        import pywintypes
    except ImportError:
        # Fallback: PID file with better process checking
        pid_file = os.path.join(os.environ.get("TEMP", ""), "voiceinput.pid")
        if os.path.exists(pid_file):
            try:
                old_pid = int(open(pid_file).read().strip())
                # Проверяем, жив ли процесс через psutil (более надёжно)
                try:
                    import psutil
                    if psutil.pid_exists(old_pid):
                        try:
                            proc = psutil.Process(old_pid)
                            # Проверяем, что это действительно python процесс
                            if 'python' in proc.name().lower():
                                print("VoiceInput is already running!")
                                return False
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass
                except ImportError:
                    # Fallback: проверка через ctypes
                    import ctypes
                    kernel32 = ctypes.windll.kernel32
                    PROCESS_QUERY_INFORMATION = 0x0400
                    handle = kernel32.OpenProcess(PROCESS_QUERY_INFORMATION, False, old_pid)
                    if handle:
                        kernel32.CloseHandle(handle)
                        print("VoiceInput is already running!")
                        return False
                
                # Процесс не существует - удаляем старый PID файл
                os.remove(pid_file)
            except (ValueError, IOError, OSError):
                # Не можем прочитать PID файл - удаляем его
                try:
                    os.remove(pid_file)
                except:
                    pass
        
        # Создаём новый PID файл
        try:
            with open(pid_file, "w") as f:
                f.write(str(os.getpid()))
        except IOError:
            pass  # Не критично
        return True

    try:
        _mutex = win32event.CreateMutex(None, False, "Global\\VoiceInput_Singleton_Mutex")
        last_error = win32api.GetLastError()
        # ERROR_ALREADY_EXISTS = 183
        if last_error == 183:
            print("VoiceInput is already running!")
            return False
    except pywintypes.error:
        # Failed to create mutex — fallback: allow launch
        pass
    return True


# Глобальные компоненты
recorder = MicrophoneRecorder()
transcriber = Transcriber()


def _set_language_russian(tray_icon, item):
    """Callback for switching to Russian."""
    config.LANGUAGE = "Russian"
    print("Language changed to: Russian")
    tray_icon.update_menu()


def _set_language_english(tray_icon, item):
    """Callback for switching to English."""
    config.LANGUAGE = "English"
    print("Language changed to: English")
    tray_icon.update_menu()

# State
is_recording = False
current_wav_path = ""
overlay_update_thread = None
_hotkey_debounce_lock = threading.Lock()
_hotkey_last_toggle = 0.0  # время последнего переключения для debounce
_target_window_hwnd = None  # HWND окна, в которое нужно вставить текст

# Overlay (создаётся в основном потоке Qt)
overlay_widget = None


def _generate_wav_path() -> str:
    """Generate a path for the temporary WAV file."""
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    return str(config.TEMP_DIR / f"rec_{timestamp}.wav")


def on_hotkey():
    """Callback when Alt+Q is pressed — toggle recording/stop."""
    global is_recording, current_wav_path, overlay_update_thread
    global _hotkey_last_toggle, _target_window_hwnd

    # Debounce: ignore repeated presses within 0.5 sec
    now = time.time()
    with _hotkey_debounce_lock:
        if now - _hotkey_last_toggle < 0.5:
            return
        _hotkey_last_toggle = now

    if not is_recording:
        # --- Start recording ---
        is_recording = True
        current_wav_path = _generate_wav_path()

        # Save the currently active window BEFORE showing overlay
        try:
            import ctypes
            _target_window_hwnd = ctypes.windll.user32.GetForegroundWindow()
            if config.DEBUG_MODE:
                print(f"[DEBUG] Saved target window: {_target_window_hwnd}")
        except Exception as e:
            print(f"[DEBUG] Failed to save target window: {e}")
            _target_window_hwnd = None

        print(f"[{datetime.datetime.now():%H:%M:%S}] ALT+Q — Recording started: {current_wav_path}")

        recorder.start(current_wav_path)

        if overlay_widget:
            overlay_widget.show_overlay()
            
            # CRITICAL: Restore focus to target window after overlay is shown
            # Give overlay time to initialize (0.1s), then restore focus
            time.sleep(0.1)
            if _target_window_hwnd:
                try:
                    import ctypes
                    ctypes.windll.user32.SetForegroundWindow(_target_window_hwnd)
                    if config.DEBUG_MODE:
                        print(f"[DEBUG] Focus restored to target window after overlay shown: {_target_window_hwnd}")
                except Exception as e:
                    print(f"[DEBUG] Failed to restore focus after overlay: {e}")

        overlay_update_thread = threading.Thread(target=_overlay_update_loop, daemon=True)
        overlay_update_thread.start()

        # Launch auto-stop timer
        threading.Thread(target=_auto_stop_timer, daemon=True).start()
    else:
        _stop_recording()


def _stop_recording():
    """Stop recording and start transcription."""
    global is_recording

    if not is_recording:
        return

    is_recording = False

    print(f"[{datetime.datetime.now():%H:%M:%S}] Запись остановлена")

    wav_path = recorder.stop()

    # Stop level updates (no longer recording)
    # But overlay remains visible — switches to transcribing mode

    # Switch overlay to transcribing mode (do NOT hide!)
    if overlay_widget:
        overlay_widget.set_state_transcribing()

    threading.Thread(target=_do_transcribe, args=(wav_path,), daemon=True).start()


def _auto_stop_timer():
    """Timer thread: auto-stops recording after MAX_RECORDING_DURATION."""
    global is_recording
    time.sleep(config.MAX_RECORDING_DURATION)
    if is_recording:
        print(f"[{datetime.datetime.now():%H:%M:%S}] Recording limit reached ({config.MAX_RECORDING_DURATION} sec)")
        _stop_recording()


def _overlay_update_loop():
    """Thread for updating volume level in overlay."""
    global is_recording
    while is_recording:
        level = recorder.get_level()
        if overlay_widget:
            overlay_widget.set_level(level)
        time.sleep(0.05)


def _do_transcribe(wav_path: str):
    """Transcription in background thread with timeout protection."""
    global _target_window_hwnd
    
    print(f"[{datetime.datetime.now():%H:%M:%S}] Transcribing...")
    
    try:
        # Add timeout protection for transcription (max 60 seconds)
        transcription_result = [None]
        transcription_error = [None]
        
        def transcribe_worker():
            try:
                transcription_result[0] = transcriber.transcribe(wav_path)
            except Exception as e:
                transcription_error[0] = e
        
        # Run transcription in a separate thread with timeout
        print(f"[{datetime.datetime.now():%H:%M:%S}] Starting transcription thread...")
        transcribe_thread = threading.Thread(target=transcribe_worker, daemon=False)
        transcribe_thread.start()
        transcribe_thread.join(timeout=60)  # Wait max 60 seconds
        
        if transcribe_thread.is_alive():
            print(f"[{datetime.datetime.now():%H:%M:%S}] Transcription timeout - took longer than 60 seconds")
            error_msg = "Transcription timeout: operation took too long"
            path = config.DOWNLOADS_DIR / f"voice_error_{datetime.datetime.now():%Y%m%d_%H%M%S}.txt"
            path.write_text(error_msg, encoding="utf-8")
            print(f"Error saved to: {path}")
            # Clean up temporary file on timeout
            try:
                if os.path.exists(wav_path):
                    os.remove(wav_path)
            except:
                pass
            return
        
        if transcription_error[0]:
            raise transcription_error[0]
        
        text = transcription_result[0]
        if not text:
            print(f"[{datetime.datetime.now():%H:%M:%S}] Transcription returned empty result")
            # Clean up temporary file if transcription returned nothing
            try:
                if os.path.exists(wav_path):
                    os.remove(wav_path)
            except:
                pass
            return
        
        print(f"[{datetime.datetime.now():%H:%M:%S}] Result ({len(text)} chars): {text[:120]}...")
        
        # CRITICAL: Restore focus to target window before injection
        if _target_window_hwnd:
            try:
                import ctypes
                print(f"[{datetime.datetime.now():%H:%M:%S}] Restoring focus to target window: {_target_window_hwnd}")
                ctypes.windll.user32.SetForegroundWindow(_target_window_hwnd)
                # Give window time to receive focus
                time.sleep(0.3)
            except Exception as e:
                print(f"[{datetime.datetime.now():%H:%M:%S}] Failed to restore window focus: {e}")
        
        # Hide overlay RIGHT BEFORE injection starts (no delay)
        print(f"[{datetime.datetime.now():%H:%M:%S}] Hiding overlay...")
        _force_hide_overlay()
        
        # Inject text with timeout protection
        print(f"[{datetime.datetime.now():%H:%M:%S}] Starting text injection...")
        result_msg = inject_or_save(text)
        print(f"[{datetime.datetime.now():%H:%M:%S}] Injection result: {result_msg}")
        
    except Exception as e:
        error_msg = f"Transcription error: {e}"
        print(f"[{datetime.datetime.now():%H:%M:%S}] {error_msg}")
        import traceback
        traceback.print_exc()
        path = config.DOWNLOADS_DIR / f"voice_error_{datetime.datetime.now():%Y%m%d_%H%M%S}.txt"
        path.write_text(error_msg, encoding="utf-8")
        print(f"Error saved to: {path}")
    finally:
        # Ensure overlay is hidden (in case of error before injection)
        _force_hide_overlay()
        
        # Clean up temporary WAV file
        try:
            if os.path.exists(wav_path):
                os.remove(wav_path)
                if config.DEBUG_MODE:
                    print(f"[{datetime.datetime.now():%H:%M:%S}] Cleaned up temporary file: {wav_path}")
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"[{datetime.datetime.now():%H:%M:%S}] Failed to delete temporary file: {e}")
        
        # Clear target window
        _target_window_hwnd = None


def _force_hide_overlay():
    """Force hide overlay - works from any thread."""
    if overlay_widget:
        try:
            overlay_widget.hide_overlay()
            print(f"[{datetime.datetime.now():%H:%M:%S}] Overlay hidden")
        except Exception as e:
            print(f"[{datetime.datetime.now():%H:%M:%S}] Error hiding overlay: {e}")


# --- Tray icon ---
def run_tray():
    """Run tray icon in a separate thread."""
    try:
        from PIL import Image, ImageDraw
        import pystray
    except ImportError:
        print("Install: pip install pystray Pillow")
        return

    def make_icon() -> Image.Image:
        size = 64
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Kiro blue circle - максимально крупный
        kiro_blue = (37, 99, 235, 255)  # #2563EB
        
        # Большой круг с небольшим отступом от краев
        padding = 4
        draw.ellipse(
            [padding, padding, size - padding, size - padding],
            fill=kiro_blue
        )

        return img

    def on_exit(tray_icon, item):
        tray_icon.stop()
        if overlay_widget:
            overlay_widget.hide_overlay()
        recorder.stop()
        transcriber.unload()
        _cleanup_pid_file()
        print("VoiceInput exited.")
        os._exit(0)

    # Dynamic language selection callback
    def make_language_callback(language_value, language_name):
        """Create a callback for language selection."""
        def callback(tray_icon, item):
            config.LANGUAGE = language_value
            settings.set_language(language_value)
            print(f"Language changed to: {language_name} ({language_value})")
            tray_icon.update_menu()
        return callback

    # Build dynamic menu items from config.LANGUAGE_OPTIONS
    lang_items = []
    
    # First, add Chinese with submenu for dialects
    chinese_dialect_items = []
    for display_name, dialect_value in config.CHINESE_DIALECTS.items():
        chinese_dialect_items.append(
            pystray.MenuItem(
                display_name,
                make_language_callback(dialect_value, display_name),
                checked=lambda item, lang=dialect_value: config.LANGUAGE == lang
            )
        )
    
    chinese_submenu = pystray.Menu(*chinese_dialect_items)
    lang_items.append(
        pystray.MenuItem("中文 (Chinese)", chinese_submenu)
    )
    
    # Add separator after Chinese
    lang_items.append(pystray.MenuItem(None, None))
    
    # Then add all other languages (skip Chinese as it's already added)
    for display_name, language_value in config.LANGUAGE_OPTIONS.items():
        if display_name == "中文 (Chinese)":
            continue  # Skip Chinese, already added with submenu
        
        lang_items.append(
            pystray.MenuItem(
                display_name,
                make_language_callback(language_value, display_name),
                checked=lambda item, lang=language_value: config.LANGUAGE == lang
            )
        )
    
    language_menu = pystray.Menu(*lang_items)

    menu = pystray.Menu(
        pystray.MenuItem("Language", language_menu),
        pystray.MenuItem(None, None),  # separator
        pystray.MenuItem("Exit", on_exit),
    )

    lang_display = config.LANGUAGE if config.LANGUAGE else "Auto-detect"
    tray_icon = pystray.Icon(
        "VoiceInput",
        make_icon(),
        f"VoiceInput — press Alt+Q for voice input ({lang_display})",
        menu,
    )

    tray_icon.run()


# --- Entry point ---
def main():
    """Main application entry point."""
    global overlay_widget

    # Initialize user settings
    settings.initialize_settings()
    
    # Clean up old temporary recordings
    _cleanup_old_recordings()

    # Lock: only one instance
    if not _acquire_singleton_mutex():
        input("Press Enter to exit...")
        return

    print("=" * 50)
    print("  VoiceInput — Voice Input")
    print(f"  Model: {config.ASR_MODEL}")
    print(f"  Hotkey: {config.HOTKEY_KEY}")
    print(f"  Language: {config.LANGUAGE}")
    print("=" * 50)
    print()

    # 1. Load model first — so it's ready before everything else
    print("Loading model...")
    try:
        transcriber.load_model()
        print("Model ready.\n")
    except Exception as e:
        error_msg = f"Failed to load transcriber model: {e}"
        print(error_msg)
        # Clean up resources before exiting
        try:
            recorder.stop()
        except Exception:
            pass
        try:
            transcriber.unload()
        except Exception:
            pass
        _cleanup_pid_file()
        print("Exiting due to model loading error.")
        return

    # 2. Initialize overlay (no Qt needed!)
    from overlay import create_overlay_app
    _, overlay_widget = create_overlay_app()

    # 3. Start tray in background
    tray_thread = threading.Thread(target=run_tray, daemon=True)
    tray_thread.start()
    time.sleep(0.5)  # give tray time to initialize

    # 4. Start hotkey manager (toggle)
    from hotkey_manager import HotKeyManager
    hotkey_mgr = HotKeyManager(callback=on_hotkey)

    try:
        hotkey_mgr.start(config.HOTKEY_KEY)
    except Exception as e:
        print(f"Hotkey registration error: {e}")
        _cleanup_pid_file()
        sys.exit(1)

    # 5. Start main loop
    print("Ready. Press ALT+Q to start...")
    print("To exit — right-click the tray icon → Exit.")
    print()

    # Hide console window — application runs in background via tray
    _hide_console_window()

    try:
        # Keep main thread alive
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        hotkey_mgr.stop()
        if overlay_widget:
            overlay_widget.hide_overlay()
        transcriber.unload()
        _cleanup_pid_file()


def _cleanup_pid_file():
    """Clean up PID file on exit."""
    try:
        pid_file = os.path.join(os.environ.get("TEMP", ""), "voiceinput.pid")
        if os.path.exists(pid_file):
            os.remove(pid_file)
    except Exception:
        pass


def _cleanup_old_recordings():
    """Clean up all temporary WAV files on startup."""
    try:
        temp_dir = config.TEMP_DIR
        if temp_dir.exists():
            # Delete all .wav files from previous sessions
            for wav_file in temp_dir.glob("rec_*.wav"):
                try:
                    wav_file.unlink()
                    if config.DEBUG_MODE:
                        print(f"Cleaned up old recording: {wav_file.name}")
                except Exception:
                    pass
    except Exception as e:
        if config.DEBUG_MODE:
            print(f"Failed to clean up old recordings: {e}")


if __name__ == "__main__":
    main()
