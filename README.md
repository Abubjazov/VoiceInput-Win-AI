# <img src="voiceicon.ico" alt="VoiceInput Logo" height="36" style="vertical-align: -8px;"/> VoiceInput

**Simple voice input application for Windows with support for 52 languages**

[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.13.13-blue.svg)](https://www.python.org/downloads/)
[![CUDA](https://img.shields.io/badge/CUDA-11.7+-green.svg)](https://developer.nvidia.com/cuda-downloads)
[![Model](https://img.shields.io/badge/model-Qwen3--ASR--0.6B-orange.svg)](https://github.com/QwenLM/Qwen3-ASR)

---

**English** | **[Русский](README.ru.md)**

</div>

---

## 📖 About

**VoiceInput** is an open-source voice input application for Windows that uses the modern neural network model **Qwen3-ASR-0.6B** from Alibaba Cloud. The application runs in the background via the system tray and allows you to quickly convert speech to text with a single hotkey press.

### 🔒 Privacy & Security

**Your data stays on your computer!** VoiceInput processes all audio recordings using a local AI model running entirely on your machine. No data is sent to external servers or the internet. Your voice recordings and recognized text remain completely private and secure.

- ✅ **100% Local Processing** — all speech recognition happens on your computer
- ✅ **No Internet Required** — works offline after initial model download
- ✅ **No Data Collection** — we don't collect, store, or transmit your data
- ✅ **Complete Privacy** — your conversations and text stay private

### 🎯 What is it for?

- **Fast text input** — speak instead of typing
- **Multilingual** — support for 52 languages and dialects
- **Local processing** — everything works on your computer, no data sent to the internet
- **Universal** — works in any application (browsers, messengers, editors, terminals)
- **Convenient** — minimalist interface, hotkey operation

---

## ✨ Features

### 🌍 Multilingual
- **52 languages and dialects** including Russian, English, Chinese, Arabic, German, French, and many others
- **22 Chinese dialects** with separate submenu
- **Auto language detection** — the model automatically recognizes the speech language
- **Settings persistence** — selected language is remembered

### 🎨 Modern Interface
- **Minimalist overlay** in Kiro signature blue color
- **Visual indication** — pulsing circle during recording, animated dots during processing
- **Tray operation** — doesn't take up space on the taskbar
- **Hidden window** — application runs in the background

### ⚡ Performance
- **Fast model** — Qwen3-ASR-0.6B (~2-3 GB VRAM)
- **Local processing** — no internet required
- **GPU acceleration** — uses CUDA for fast transcription
- **Optimized injection** — multiple text insertion methods for maximum compatibility

### 🛡️ Reliability
- **Hang protection** — timeouts for all operations
- **Auto-stop** — recording stops after 3 minutes
- **Error handling** — on failure, text is saved to file
- **Single instance** — protection against multiple launches

---

## 🚀 Installation

### System Requirements

- **OS:** Windows 10/11
- **Python:** 3.13.13 (must be installed before setup)
- **GPU:** NVIDIA with CUDA support (minimum 2 GB VRAM)
- **CUDA:** 11.7 or higher
- **Drivers:** Latest NVIDIA drivers

### Python Installation

Before installing VoiceInput, you need to install Python 3.13.13:

**Option 1: Via winget (recommended):**
```bash
winget install --id Python.Python.3.13
```

**Option 2: Manual installation:**
1. Download Python 3.13.13 from [official website](https://www.python.org/downloads/)
2. Run the installer
3. ✅ Check "Add Python to PATH" during installation
4. Complete the installation

**Verify installation:**
```bash
python --version
# Should output: Python 3.13.13
```

### Quick Installation

1. **Clone the repository:**
```bash
git clone https://github.com/yourusername/VoiceInput.git
cd VoiceInput
```

2. **Run the installer:**
```bash
INSTALL.bat
```

The installer will automatically:
- Install all Python dependencies from requirements.txt
- Detect CUDA version and install corresponding PyTorch
- Create desktop shortcut (launches START.bat)

### Manual Installation

If automatic installation doesn't work:

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Install PyTorch with CUDA (replace cu121 with your CUDA version)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

# 3. Create shortcut (optional)
powershell.exe -ExecutionPolicy Bypass -File mkshortcut.ps1
```

### Installation Verification

After installation, verify everything works:

```bash
# Run the application
START.bat

# Or directly via Python
python main.py
```

**⚠️ First Launch:**
On the first launch, the application will download the Qwen3-ASR-0.6B model (~600 MB). This may take several minutes depending on your internet connection. The model is downloaded only once and will be cached for future use.

You will see:
```
Loading model...
Downloading model files... (this happens only on first launch)
Model ready.
```

---

## 📝 Usage

### Launching the Application

**Via shortcut:**
- Double-click the `VoiceInput` shortcut on the desktop

**Via command line:**
```bash
python main.py
```

**Via batch file:**
```bash
START.bat
```

**💡 Note:** On first launch, the application will download the AI model (~600 MB). This is a one-time process and may take a few minutes. Subsequent launches will be instant.

### Basic Operation

1. **Launch the application** — icon will appear in the system tray
2. **Press Alt+Q** — recording starts (blue overlay with pulsing circle appears)
3. **Speak** — circle reacts to voice level
4. **Press Alt+Q again** — recording stops, processing begins (animated dots)
5. **Text is inserted** — recognized text is automatically inserted into the active window

### Hotkeys

| Key | Action |
|-----|--------|
| `Alt+Q` | Start/stop recording |

### Tray Menu

Right-click the tray icon:

- **Language** — select recognition language
  - **中文 (Chinese)** → submenu with 22 dialects
  - 29 other languages
  - **Auto-detect** — automatic language detection
- **Exit** — exit the application

### Configuration

Main settings are in the `config.py` file:

```python
# Model (0.6B or 1.7B)
ASR_MODEL = "Qwen/Qwen3-ASR-0.6B"

# Language (None = auto-detect)
LANGUAGE = None

# Hotkey
HOTKEY_KEY = "alt+q"

# Maximum recording time (seconds)
MAX_RECORDING_DURATION = 3 * 60  # 3 minutes

# Debug mode
DEBUG_MODE = True
```

User settings (selected language) are saved in:
```
%USERPROFILE%\.voiceinput_settings.json
```

---

## 🌐 Supported Languages

### Main Languages (30)

<details>
<summary>Show all languages</summary>

- 中文 (Chinese)
- English
- Русский (Russian)
- العربية (Arabic)
- Deutsch (German)
- Français (French)
- Español (Spanish)
- Português (Portuguese)
- Bahasa Indonesia
- Italiano (Italian)
- 한국어 (Korean)
- ไทย (Thai)
- Tiếng Việt (Vietnamese)
- 日本語 (Japanese)
- Türkçe (Turkish)
- हिन्दी (Hindi)
- Bahasa Melayu (Malay)
- Nederlands (Dutch)
- Svenska (Swedish)
- Dansk (Danish)
- Suomi (Finnish)
- Polski (Polish)
- Čeština (Czech)
- Filipino
- فارسی (Persian)
- Ελληνικά (Greek)
- Magyar (Hungarian)
- Македонски (Macedonian)
- Română (Romanian)
- 粵語 (Cantonese)

</details>

### Chinese Dialects (22)

<details>
<summary>Show all dialects</summary>

- Standard Chinese
- Anhui (安徽话)
- Dongbei (东北话)
- Fujian (福建话)
- Gansu (甘肃话)
- Guizhou (贵州话)
- Hebei (河北话)
- Henan (河南话)
- Hubei (湖北话)
- Hunan (湖南话)
- Jiangxi (江西话)
- Ningxia (宁夏话)
- Shandong (山东话)
- Shaanxi (陕西话)
- Shanxi (山西话)
- Sichuan (四川话)
- Tianjin (天津话)
- Yunnan (云南话)
- Zhejiang (浙江话)
- Cantonese - Hong Kong (粤语-香港)
- Cantonese - Guangdong (粤语-广东)

</details>

More details: [LANGUAGES.md](LANGUAGES.md)

---

## 🔧 Architecture

### Project Components

```
VoiceInput/
├── main.py              # Main module, entry point
├── config.py            # Application configuration
├── settings.py          # User settings management
├── recorder.py          # Microphone audio recording
├── transcriber.py       # Transcription using Qwen3-ASR
├── text_injector.py     # Text insertion into active window
├── overlay.py           # Visual overlay (Tkinter)
├── hotkey_manager.py    # Hotkey handling
├── requirements.txt     # Python dependencies
├── INSTALL.bat          # Automatic installer
├── install.ps1          # PowerShell installation script
├── START.bat            # Application launcher
├── mkshortcut.ps1       # Desktop shortcut creation
├── clear_lock.bat       # Lock file cleanup
├── voiceicon.ico        # Application icon
├── LICENSE              # Apache 2.0 License
├── README.md            # Project documentation (English)
├── README.ru.md         # Project documentation (Russian)
└── LANGUAGES.md         # List of supported languages
```

### Technologies

- **ASR model:** [Qwen3-ASR-0.6B](https://github.com/QwenLM/Qwen3-ASR) from Alibaba Cloud
- **GUI:** Tkinter (overlay), pystray (tray icon)
- **Audio:** sounddevice, soundfile
- **ML:** PyTorch, qwen-asr
- **Text injection:** Windows API (SendInput, Clipboard)

### Utilities

- **INSTALL.bat** — automatic installer (calls install.ps1)
- **install.ps1** — PowerShell script for installing dependencies and PyTorch
- **START.bat** — application launcher
- **mkshortcut.ps1** — desktop shortcut creation
- **clear_lock.bat** — lock file cleanup on hang
- **create_icon.py** — application icon generation

---

## ❓ FAQ

### Application won't start

**Problem:** Error loading model

**Solution:**
- Make sure PyTorch with CUDA is installed
- Check that you have enough VRAM (minimum 2 GB)
- Try running with `DEBUG_MODE = True` in `config.py`

### Text not inserting

**Problem:** Text is saved to file instead of inserting

**Solution:**
- Make sure cursor is in a text field
- Check that application has permission to send keys
- Try running as administrator

### Poor recognition quality

**Problem:** Model poorly recognizes speech

**Solution:**
- Speak clearly and not too fast
- Make sure microphone is configured correctly
- Try selecting a specific language instead of Auto-detect
- Reduce background noise

### Application already running

**Problem:** Message "VoiceInput is already running!"

**Solution:**
- Close previous instance via tray (right-click → Exit)
- Or run `clear_lock.bat` to clear lock file
- Check Task Manager for hung python.exe processes

### Overlay won't disappear

**Problem:** Blue overlay stays on screen

**Solution:**
- Press Alt+Q again
- Restart the application
- Check logs in console (if `DEBUG_MODE = True`)

---

## 🗑️ Uninstallation

### Complete Application Removal

1. **Close the application:**
   - Right-click tray icon → Exit
   - Or terminate python.exe process in Task Manager

2. **Delete project files:**
```bash
# Navigate to parent folder and delete project
cd ..
rmdir /s /q VoiceInput
```

3. **Delete user settings:**
```bash
# Delete settings file
del %USERPROFILE%\.voiceinput_settings.json
```

4. **Delete shortcut:**
   - Delete `VoiceInput.lnk` shortcut from desktop

5. **Delete temporary files:**
```bash
# Delete temporary folder with recordings
rmdir /s /q %TEMP%\VoiceInput

# Delete lock file (if remaining)
del %TEMP%\voiceinput.pid
```

6. **Delete model cache (optional):**
```bash
# Delete cached Qwen3-ASR model (~600 MB)
rmdir /s /q %USERPROFILE%\.cache\huggingface
# Or only Qwen3-ASR model:
rmdir /s /q %USERPROFILE%\.cache\huggingface\hub\models--Qwen--Qwen3-ASR-0.6B
```

### Uninstall Python Dependencies (optional)

If you no longer use Python for other projects:

```bash
# Uninstall all dependencies from requirements.txt
pip uninstall -r requirements.txt -y

# Uninstall PyTorch
pip uninstall torch torchvision torchaudio -y
```

### Uninstall Python (optional)

If you installed Python specifically for VoiceInput and don't need it anymore:

**Via winget:**
```bash
winget uninstall --id Python.Python.3.13
```

**Via Control Panel:**
1. Open Control Panel → Programs and Features
2. Find "Python 3.13.13"
3. Click "Uninstall"

### Quick Cleanup

For quick cleanup of temporary files without removing the application:

```bash
# Run cleanup utility
clear_lock.bat
```

---

## 📄 License

This project is distributed under the **Apache License 2.0**. See [LICENSE](LICENSE) file for details.

### Used Libraries

- [Qwen3-ASR](https://github.com/QwenLM/Qwen3-ASR) — Apache 2.0
- [PyTorch](https://pytorch.org/) — BSD-style license
- [pystray](https://github.com/moses-palmer/pystray) — LGPL
- Other dependencies — see [requirements.txt](requirements.txt)

---

## 🙏 Acknowledgments

- **Alibaba Cloud** for the [Qwen3-ASR](https://github.com/QwenLM/Qwen3-ASR) model
- **Python Software Foundation** and all Python contributors for creating and developing the programming language
- **Developers of libraries:** PyTorch, pystray, sounddevice, Pillow, and all other dependencies
- All contributors and users of the project

---

## 📞 Contacts

- **Issues:** [GitHub Issues](https://github.com/Abubjazov/VoiceInput-Win-AI/issues)
- **Email:** abubjazov@proton.me


---

<div align="center">

**Made with ❤️ for the community**

⭐ Star the project if you like it!

</div>
