"""
Record audio from microphone via sounddevice.
Saves to WAV file with parameters compatible with Qwen3-ASR.
"""
import queue
import threading
import numpy as np
import soundfile as sf
import sounddevice as sd

import config


class MicrophoneRecorder:
    """Stream recording from microphone."""

    def __init__(self, sample_rate: int = config.SAMPLE_RATE, channels: int = config.CHANNELS):
        self.sample_rate = sample_rate
        self.channels = channels
        self._q: queue.Queue = queue.Queue()
        self._recording = False
        self._stream = None
        self._thread = None
        self._output_path: str = ""
        self._audio_buffer = []
        self._lock = threading.Lock()
        # For overlay — current volume level
        self._current_level = 0.0

    def start(self, output_path: str):
        """Start recording to specified file."""
        self._output_path = output_path
        self._recording = True
        self._audio_buffer = []
        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype=np.float32,
            callback=self._audio_callback,
        )
        self._stream.start()

    def stop(self) -> str:
        """Stop recording and save file. Returns path to file."""
        self._recording = False
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None

        # Сохраняем только если есть путь и данные
        if self._output_path and self._audio_buffer:
            audio = np.concatenate(self._audio_buffer, axis=0)
            sf.write(self._output_path, audio, self.sample_rate)

        return self._output_path

    def _audio_callback(self, indata, frames, time_info, status):
        """sounddevice callback — receives audio data."""
        if status:
            pass  # can be logged
        if self._recording:
            chunk = indata.copy()
            self._audio_buffer.append(chunk)
            # Update volume level for overlay (+15% sensitivity boost)
            with self._lock:
                self._current_level = float(np.sqrt(np.mean(indata ** 2))) * 1.5

    def get_level(self) -> float:
        """Current volume level (0.0 — 1.0)."""
        with self._lock:
            return self._current_level

    @property
    def is_recording(self) -> bool:
        return self._recording

    @staticmethod
    def list_devices():
        """List audio devices for debugging."""
        print(sd.query_devices())
