"""
User settings management for VoiceInput.
Saves and loads user preferences.
"""
import json
from pathlib import Path
import config

# Settings file location
SETTINGS_FILE = Path.home() / ".voiceinput_settings.json"

def load_settings():
    """Load user settings from file."""
    if not SETTINGS_FILE.exists():
        return {}
    
    try:
        with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Failed to load settings: {e}")
        return {}

def save_settings(settings):
    """Save user settings to file."""
    try:
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"Failed to save settings: {e}")
        return False

def get_language():
    """Get saved language preference."""
    settings = load_settings()
    return settings.get('language', None)  # Default to Auto-detect (None)

def set_language(language):
    """Save language preference."""
    settings = load_settings()
    settings['language'] = language
    save_settings(settings)
    # Update config
    config.LANGUAGE = language

def initialize_settings():
    """Initialize settings on app start."""
    saved_language = get_language()
    config.LANGUAGE = saved_language
    print(f"Loaded language setting: {config.LANGUAGE}")
