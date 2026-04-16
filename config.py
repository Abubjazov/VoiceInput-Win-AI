"""
VoiceInput application configuration.
"""
import os
from pathlib import Path

# --- Debug Mode ---
# Set to True for debugging text injection (logs to console)
DEBUG_MODE = False

# --- Model ---
# Available options: "Qwen/Qwen3-ASR-1.7B" or "Qwen/Qwen3-ASR-0.6B"
# 1.7B requires ~4-6 GB VRAM, 0.6B ~2-3 GB
# ASR_MODEL = "Qwen/Qwen3-ASR-1.7B"

# If 1.7B doesn't fit in VRAM, switch to:
ASR_MODEL = "Qwen/Qwen3-ASR-0.6B"

# Data format: float16 for GPU (GTX 1650 doesn't support bfloat16)
DTYPE = "float16"
DEVICE = "cuda:0"

# Maximum number of tokens during generation
MAX_NEW_TOKENS = 4096

# --- Transcription language ---
# Available options: language codes from Qwen3-ASR-0.6B (52 languages supported)
# Set to None for auto-detection (default)
LANGUAGE = None  # Auto-detect by default

# Full list of supported languages by Qwen3-ASR-0.6B
LANGUAGE_OPTIONS = {
    "中文 (Chinese)": "Chinese",
    "English": "English",
    "Русский (Russian)": "Russian",
    "العربية (Arabic)": "Arabic",
    "Deutsch (German)": "German",
    "Français (French)": "French",
    "Español (Spanish)": "Spanish",
    "Português (Portuguese)": "Portuguese",
    "Bahasa Indonesia": "Indonesian",
    "Italiano (Italian)": "Italian",
    "한국어 (Korean)": "Korean",
    "ไทย (Thai)": "Thai",
    "Tiếng Việt (Vietnamese)": "Vietnamese",
    "日本語 (Japanese)": "Japanese",
    "Türkçe (Turkish)": "Turkish",
    "हिन्दी (Hindi)": "Hindi",
    "Bahasa Melayu (Malay)": "Malay",
    "Nederlands (Dutch)": "Dutch",
    "Svenska (Swedish)": "Swedish",
    "Dansk (Danish)": "Danish",
    "Suomi (Finnish)": "Finnish",
    "Polski (Polish)": "Polish",
    "Čeština (Czech)": "Czech",
    "Filipino": "Filipino",
    "فارسی (Persian)": "Persian",
    "Ελληνικά (Greek)": "Greek",
    "Magyar (Hungarian)": "Hungarian",
    "Македонски (Macedonian)": "Macedonian",
    "Română (Romanian)": "Romanian",
    "粵語 (Cantonese)": "Cantonese",
    "Auto-detect": None,
}

# Chinese dialects (22 dialects) - submenu for Chinese
CHINESE_DIALECTS = {
    "Standard Chinese": "Chinese",
    "Anhui (安徽话)": "Anhui",
    "Dongbei (东北话)": "Dongbei",
    "Fujian (福建话)": "Fujian",
    "Gansu (甘肃话)": "Gansu",
    "Guizhou (贵州话)": "Guizhou",
    "Hebei (河北话)": "Hebei",
    "Henan (河南话)": "Henan",
    "Hubei (湖北话)": "Hubei",
    "Hunan (湖南话)": "Hunan",
    "Jiangxi (江西话)": "Jiangxi",
    "Ningxia (宁夏话)": "Ningxia",
    "Shandong (山东话)": "Shandong",
    "Shaanxi (陕西话)": "Shaanxi",
    "Shanxi (山西话)": "Shanxi",
    "Sichuan (四川话)": "Sichuan",
    "Tianjin (天津话)": "Tianjin",
    "Yunnan (云南话)": "Yunnan",
    "Zhejiang (浙江话)": "Zhejiang",
    "Cantonese - Hong Kong (粤语-香港)": "Cantonese-HK",
    "Cantonese - Guangdong (粤语-广东)": "Cantonese-GD",
}

# --- Hotkey ---
# Global key for starting/stopping recording
HOTKEY_KEY = "alt+q"

# --- Audio ---
SAMPLE_RATE = 16000  # Sample rate for ASR
CHANNELS = 1         # Mono

# --- Temporary folder for recordings ---
TEMP_DIR = Path(os.environ.get("TEMP", Path.home() / "AppData/Local/Temp")) / "VoiceInput"
TEMP_DIR.mkdir(parents=True, exist_ok=True)

# --- Save folder (when no input focus) ---
DOWNLOADS_DIR = Path.home() / "Downloads"
DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)

# --- File name format ---
# voice_YYYYMMDD_HHMMSS_N.txt
FILENAME_PREFIX = "voice"

# --- Overlay ---
# Overlay window size (pixels)
OVERLAY_SIZE = (400, 280)
# Pulsing color (RGBA) — purple tones
OVERLAY_ACCENT_COLOR = (155, 89, 255, 200)

# --- Maximum recording time (seconds) ---
# 3 minutes
MAX_RECORDING_DURATION = 3 * 60

# --- Text Injection Timeout ---
# Maximum duration for all clipboard and SendInput operations (seconds)
INJECTION_TIMEOUT = 5.0
# Timeout for individual clipboard operations (seconds)
CLIPBOARD_QUEUE_TIMEOUT = 1.0
