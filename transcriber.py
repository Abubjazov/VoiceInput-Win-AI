"""
Wrapper over qwen-asr for audio file transcription.
Uses Qwen3-ASR model (1.7B or 0.6B).
"""
import torch
from qwen_asr import Qwen3ASRModel

import config


class Transcriber:
    """Lazily loads model and transcribes audio files."""

    def __init__(self):
        self._model = None

    def load_model(self):
        """Загрузить модель (ленивая инициализация)."""
        self._load_model()

    def _load_model(self):
        """Load model (lazy initialization)."""
        if self._model is not None:
            return

        dtype = torch.float16 if config.DTYPE == "float16" else torch.bfloat16

        print(f"Loading model {config.ASR_MODEL}...")
        self._model = Qwen3ASRModel.from_pretrained(
            config.ASR_MODEL,
            dtype=dtype,
            device_map=config.DEVICE,
            max_new_tokens=config.MAX_NEW_TOKENS,
        )
        print("Model loaded.")

    def transcribe(self, audio_path: str, language: str = None) -> str:
        """
        Transcribe audio file with timeout protection.
        If language=None — uses value from config.
        Returns recognize text.
        """
        self._load_model()

        lang = language if language is not None else config.LANGUAGE

        try:
            results = self._model.transcribe(
                audio=audio_path,
                language=lang,
            )
            return results[0].text.strip()
        except Exception as e:
            # Log error and re-raise
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Transcription error: {e}")
            raise

    def unload(self):
        """Unload model from memory (free VRAM)."""
        if self._model is not None:
            del self._model
            self._model = None
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
