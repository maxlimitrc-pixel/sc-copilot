"""Speech-to-text for SC Copilot using faster-whisper (fully local).

Two interaction modes are supported:

* push-to-talk  -> record_utterance(): press Enter, speak, stops on silence.
* wake word     -> transcribe(): transcribe a short mono float32 buffer that the
                   caller captured continuously (used to detect the wake phrase).

faster-whisper expects 16 kHz mono float32 audio in [-1, 1].
"""

from __future__ import annotations

import queue
import time
from dataclasses import dataclass
from typing import Optional

import numpy as np

try:
    import sounddevice as sd
except Exception as exc:  # pragma: no cover - hardware/driver dependent
    sd = None
    _SD_IMPORT_ERROR = exc
else:
    _SD_IMPORT_ERROR = None

try:
    from faster_whisper import WhisperModel
except Exception as exc:  # pragma: no cover
    WhisperModel = None
    _FW_IMPORT_ERROR = exc
else:
    _FW_IMPORT_ERROR = None


@dataclass
class STTConfig:
    model: str = "small.en"
    language: str = "en"
    vad: bool = True
    silence_seconds: float = 1.2
    max_record_seconds: float = 20.0
    energy_threshold: float = 0.012
    sample_rate: int = 16000
    channels: int = 1
    input_device: Optional[int] = None
    # faster-whisper compute: "auto" picks cuda if a GPU + ctranslate2 build is present
    compute_type: str = "auto"


class SpeechToText:
    """Wraps a faster-whisper model and the microphone."""

    def __init__(self, config: STTConfig):
        if sd is None:
            raise RuntimeError(
                "sounddevice is not available. Install it with "
                "`pip install sounddevice` and ensure a working PortAudio backend. "
                f"Original error: {_SD_IMPORT_ERROR}"
            )
        if WhisperModel is None:
            raise RuntimeError(
                "faster-whisper is not available. Install it with "
                "`pip install faster-whisper`. "
                f"Original error: {_FW_IMPORT_ERROR}"
            )
        self.cfg = config
        # device="auto" lets ctranslate2 use the GPU when possible, else CPU.
        self.model = WhisperModel(config.model, device="auto", compute_type=config.compute_type)

    # ------------------------------------------------------------------ #
    # Core transcription
    # ------------------------------------------------------------------ #
    def transcribe(self, audio: np.ndarray) -> str:
        """Transcribe a 1-D float32 mono buffer sampled at cfg.sample_rate."""
        if audio.size == 0:
            return ""
        audio = np.asarray(audio, dtype=np.float32).reshape(-1)
        segments, _info = self.model.transcribe(
            audio,
            language=self.cfg.language,
            vad_filter=self.cfg.vad,
            beam_size=1,
        )
        text = " ".join(seg.text.strip() for seg in segments).strip()
        return text

    # ------------------------------------------------------------------ #
    # Microphone capture helpers
    # ------------------------------------------------------------------ #
    def _audio_callback(self, indata, frames, time_info, status):
        # Push every block into the queue for later analysis.
        self._q.put(indata.copy())

    def record_utterance(self) -> str:
        """Record from the mic until trailing silence, then transcribe.

        Stops when either `silence_seconds` of sub-threshold audio is seen after
        speech started, or `max_record_seconds` is reached.
        """
        self._q: "queue.Queue[np.ndarray]" = queue.Queue()
        sr = self.cfg.sample_rate
        block = 1024  # frames per callback

        chunks: list[np.ndarray] = []
        started = False
        silence_blocks = 0
        needed_silence = max(1, int(self.cfg.silence_seconds * sr / block))
        max_blocks = int(self.cfg.max_record_seconds * sr / block)
        t0 = time.time()

        with sd.InputStream(
            samplerate=sr,
            channels=self.cfg.channels,
            dtype="float32",
            blocksize=block,
            device=self.cfg.input_device,
            callback=self._audio_callback,
        ):
            while True:
                block_data = self._q.get()
                mono = block_data.mean(axis=1) if block_data.shape[1] > 1 else block_data[:, 0]
                chunks.append(mono)
                rms = float(np.sqrt(np.mean(mono ** 2)))

                if rms >= self.cfg.energy_threshold:
                    started = True
                    silence_blocks = 0
                elif started:
                    silence_blocks += 1

                if started and silence_blocks >= needed_silence:
                    break
                if len(chunks) >= max_blocks:
                    break
                if time.time() - t0 > self.cfg.max_record_seconds + 2:
                    break

        if not started:
            return ""
        audio = np.concatenate(chunks).astype(np.float32)
        return self.transcribe(audio)

    def list_input_devices(self):
        """Return the list of input devices (for troubleshooting)."""
        if sd is None:
            return []
        return sd.query_devices(kind="input")
