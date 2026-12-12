"""Text-to-speech for SC Copilot using Piper (fully local).

Piper voice models are .onnx files (with a matching .onnx.json config) that
setup.sh downloads into voices/models/. We synthesise text to a float32 PCM
buffer and play it through sounddevice.

The module supports both the modern `piper` Python API (piper-tts >= 1.2) and,
as a fallback, the `piper` command-line binary, so it works across installs.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np

try:
    import sounddevice as sd
except Exception as exc:  # pragma: no cover
    sd = None
    _SD_IMPORT_ERROR = exc
else:
    _SD_IMPORT_ERROR = None


@dataclass
class TTSConfig:
    models_dir: Path
    output_device: Optional[int] = None
    length_scale: float = 1.0
    noise_scale: float = 0.667
    noise_w_scale: float = 0.8


class TextToSpeech:
    """Synthesises and speaks text with a chosen Piper voice."""

    def __init__(self, config: TTSConfig):
        if sd is None:
            raise RuntimeError(
                f"sounddevice is required for audio playback. Original error: {_SD_IMPORT_ERROR}"
            )
        self.cfg = config
        self.models_dir = Path(config.models_dir)
        self._voice = None          # cached PiperVoice (modern API)
        self._voice_name = None
        self._sample_rate = 22050   # most Piper medium models are 22050 Hz

    # ------------------------------------------------------------------ #
    def _model_path(self, voice_basename: str) -> Path:
        p = self.models_dir / f"{voice_basename}.onnx"
        if not p.exists():
            raise FileNotFoundError(
                f"Piper voice model not found: {p}. Run setup.sh to download voices."
            )
        return p

    def load_voice(self, voice_basename: str):
        """Load (and cache) a Piper voice model by basename."""
        if self._voice_name == voice_basename and self._voice is not None:
            return
        model_path = self._model_path(voice_basename)
        self._voice = None
        self._voice_name = voice_basename

        # Preferred: modern piper Python API.
        try:
            from piper import PiperVoice  # piper-tts >= 1.2
            try:
                from piper import SynthesisConfig
                voice = PiperVoice.load(str(model_path))
                voice.synthesis_config = SynthesisConfig(
                    length_scale=self.cfg.length_scale,
                    noise_scale=self.cfg.noise_scale,
                    noise_w_scale=self.cfg.noise_w_scale,
                )
            except Exception:
                voice = PiperVoice.load(str(model_path))
            self._voice = voice
            try:
                self._sample_rate = voice.config.sample_rate
            except Exception:
                self._sample_rate = 22050
        except Exception:
            # Fall back to the CLI binary at synth() time.
            self._voice = None

    # ------------------------------------------------------------------ #
    def synth(self, text: str) -> np.ndarray:
        """Return synthesised audio as float32 mono at self._sample_rate."""
        text = (text or "").strip()
        if not text:
            return np.zeros(0, dtype=np.float32)

        if self._voice is not None:
            return self._synth_python(text)
        return self._synth_cli(text)

    def _synth_python(self, text: str) -> np.ndarray:
        samples: list[np.ndarray] = []
        for chunk in self._voice.synthesize(text):
            # chunk.audio_int16_bytes is little-endian int16 PCM
            raw = chunk.audio_int16_bytes
            pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
            samples.append(pcm)
            try:
                self._sample_rate = chunk.sample_rate
            except Exception:
                pass
        if not samples:
            return np.zeros(0, dtype=np.float32)
        return np.concatenate(samples).astype(np.float32)

    def _synth_cli(self, text: str) -> np.ndarray:
        if shutil.which("piper") is None:
            raise RuntimeError(
                "Neither the piper Python API nor the `piper` CLI is available. "
                "Install with `pip install piper-tts`."
            )
        model_path = self._model_path(self._voice_name)
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
            wav_path = Path(tf.name)
        try:
            subprocess.run(
                ["piper", "--model", str(model_path), "--output_file", str(wav_path)],
                input=text.encode("utf-8"),
                check=True,
            )
            with wave.open(str(wav_path), "rb") as wf:
                self._sample_rate = wf.getframerate()
                frames = wf.readframes(wf.getnframes())
            pcm = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
            return pcm
        finally:
            wav_path.unlink(missing_ok=True)

    # ------------------------------------------------------------------ #
    def speak(self, text: str, block: bool = True):
        """Synthesise and play `text`. If block=False, returns the playback handle."""
        audio = self.synth(text)
        if audio.size == 0:
            return None
        handle = sd.play(audio, samplerate=self._sample_rate, device=self.cfg.output_device)
        if block:
            sd.wait()
        return handle

    @staticmethod
    def stop():
        """Stop any in-flight playback (barge-in)."""
        if sd is not None:
            sd.stop()
