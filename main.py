#!/usr/bin/env python3
"""SC Copilot v1 — local voice assistant for Star Citizen.

Pipeline:  mic -> faster-whisper (STT) -> Ollama LLM (SC brain) -> Piper (TTS) -> speaker

Modes:
  * push-to-talk (default): press Enter, speak, it stops on silence.
  * wake word (--wake):     mic stays hot; the copilot answers when it hears
                            "hey copilot".

Usage:
    python main.py
    python main.py --voice Rex
    python main.py --voice Jax --model llama3.1:8b
    python main.py --wake
    python main.py --config config.yaml

Ctrl+C shuts down cleanly.
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

import numpy as np
import yaml

from pipeline.stt import SpeechToText, STTConfig
from pipeline.llm import SCBrain, LLMConfig
from pipeline.tts import TextToSpeech, TTSConfig
from pipeline.voice_selector import VoiceRegistry, Voice

ROOT = Path(__file__).resolve().parent
BRAIN_DIR = ROOT / "sc_brain"


# ---------------------------------------------------------------------- #
# Config + wiring
# ---------------------------------------------------------------------- #
def load_config(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def build_components(cfg: dict, voice: Voice, model_override: str | None):
    stt_cfg = STTConfig(
        model=cfg["stt"].get("model", "small.en"),
        language=cfg["stt"].get("language", "en"),
        vad=cfg["stt"].get("vad", True),
        silence_seconds=cfg["stt"].get("silence_seconds", 1.2),
        max_record_seconds=cfg["stt"].get("max_record_seconds", 20),
        energy_threshold=cfg["stt"].get("energy_threshold", 0.012),
        sample_rate=cfg["audio"].get("sample_rate", 16000),
        channels=cfg["audio"].get("channels", 1),
        input_device=cfg["audio"].get("input_device"),
    )

    llm_cfg = LLMConfig(
        ollama_url=cfg["llm"].get("ollama_url", "http://localhost:11434"),
        model=model_override or cfg["llm"].get("model", "llama3.1:8b"),
        temperature=cfg["llm"].get("temperature", 0.7),
        max_tokens=cfg["llm"].get("max_tokens", 512),
        use_reference_data=cfg["llm"].get("use_reference_data", True),
        use_patch_notes=cfg["llm"].get("use_patch_notes", True),
    )

    tts_cfg = TTSConfig(
        models_dir=ROOT / "voices" / "models",
        output_device=cfg["tts"].get("output_device"),
        length_scale=cfg["tts"].get("length_scale", 1.0),
        noise_scale=cfg["tts"].get("noise_scale", 0.667),
        noise_w_scale=cfg["tts"].get("noise_w_scale", 0.8),
    )

    print(f"[1/3] Loading STT model '{stt_cfg.model}' ...")
    stt = SpeechToText(stt_cfg)

    print(f"[2/3] Connecting to Ollama at {llm_cfg.ollama_url} (model {llm_cfg.model}) ...")
    brain = SCBrain(llm_cfg, BRAIN_DIR)
    if not brain.health_check():
        print(f"  ! Warning: model '{llm_cfg.model}' not found in Ollama. "
              f"Run: ollama pull {llm_cfg.model}")

    print(f"[3/3] Loading Piper voice '{voice.name}' ({voice.piper_voice}) ...")
    tts = TextToSpeech(tts_cfg)
    tts.load_voice(voice.piper_voice)

    return stt, brain, tts


# ---------------------------------------------------------------------- #
# Wake-word detection
# ---------------------------------------------------------------------- #
_WAKE_RE = re.compile(r"\b(hey\s+copilot|hey\s+computer|ok\s+copilot|copilot)\b", re.I)


def wake_detected(text: str) -> bool:
    return bool(_WAKE_RE.search(text or ""))


def strip_wake(text: str) -> str:
    return _WAKE_RE.sub("", text or "").strip(" ,.!?")


# ---------------------------------------------------------------------- #
# Answer + speak (streams LLM, speaks sentence-by-sentence for low latency)
# ---------------------------------------------------------------------- #
_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")


def ask_and_speak(brain: SCBrain, tts: TextToSpeech, voice: Voice,
                  question: str, cfg: dict) -> None:
    ui = cfg.get("ui", {})
    if ui.get("echo_transcript", True):
        print(f"\n  you: {question}")
    print("  copilot: ", end="", flush=True)

    full_parts: list[str] = []
    pending = ""
    speaking = False
    try:
        for chunk in brain.ask(question, voice.system_prompt_modifier):
            full_parts.append(chunk)
            if ui.get("echo_response", True):
                print(chunk, end="", flush=True)
            pending += chunk
            # Speak each completed sentence as soon as it is ready.
            sentences = _SENT_SPLIT.split(pending)
            if len(sentences) > 1:
                for s in sentences[:-1]:
                    s = s.strip()
                    if s:
                        if not speaking:
                            print("\r  speaking...        ", flush=True)
                            speaking = True
                        tts.speak(s, block=True)
                pending = sentences[-1]
        tail = pending.strip()
        if tail:
            tts.speak(tail, block=True)
    except KeyboardInterrupt:
        TextToSpeech.stop()
        raise
    if ui.get("echo_response", True):
        print()


# ---------------------------------------------------------------------- #
# Main loop
# ---------------------------------------------------------------------- #
def run_loop(stt, brain, tts, voice, cfg, wake_mode: bool):
    print("\n" + "=" * 60)
    print(f"  SC Copilot ready — voice: {voice.name} ({voice.gender})")
    print(f"  {voice.personality}")
    if wake_mode:
        print(f"  Wake word mode: say \"{cfg['wake'].get('phrase','hey copilot')}\" then ask.")
    else:
        print("  Push-to-talk: press ENTER, speak, it stops on silence.")
    print("  Ctrl+C to quit.")
    print("=" * 60)

    while True:
        try:
            if wake_mode:
                heard = stt.record_utterance()
                if not wake_detected(heard):
                    continue
                question = strip_wake(heard)
                if not question:
                    tts.speak("Yes?")
                    continue
            else:
                input("\n▶ Press ENTER to talk (Ctrl+C to quit)... ")
                print("  listening...")
                question = stt.record_utterance()

            if not question:
                if not wake_mode:
                    print("  (no speech detected)")
                continue

            ask_and_speak(brain, tts, voice, question, cfg)

        except KeyboardInterrupt:
            print("\n\n  Copilot offline. Fly safe, Commander.")
            return
        except Exception as exc:  # keep the loop alive on transient errors
            print(f"\n  [error] {exc}", file=sys.stderr)
            time.sleep(0.5)


# ---------------------------------------------------------------------- #
def main():
    parser = argparse.ArgumentParser(description="SC Copilot v1 — local Star Citizen voice assistant")
    parser.add_argument("--voice", default=None, help="Voice name (see voices/voice_registry.yaml)")
    parser.add_argument("--model", default=None, help="Ollama model name (default from config)")
    parser.add_argument("--config", default=str(ROOT / "config.yaml"), help="Path to config.yaml")
    parser.add_argument("--wake", action="store_true", help="Use wake-word mode instead of push-to-talk")
    parser.add_argument("--list-voices", action="store_true", help="List voices and exit")
    args = parser.parse_args()

    cfg_path = Path(args.config)
    if not cfg_path.exists():
        print(f"Config not found: {cfg_path}", file=sys.stderr)
        sys.exit(1)
    cfg = load_config(cfg_path)

    registry = VoiceRegistry(ROOT / cfg["voice"].get("registry", "voices/voice_registry.yaml"))
    if args.list_voices:
        for n in registry.names():
            print(n)
        return

    voice_name = args.voice or cfg["voice"].get("default", "Nova")
    try:
        voice = registry.get(voice_name)
    except KeyError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)

    wake_mode = args.wake or cfg.get("wake", {}).get("enabled", False)

    try:
        stt, brain, tts = build_components(cfg, voice, args.model)
    except (RuntimeError, FileNotFoundError) as exc:
        print(f"\nStartup failed: {exc}", file=sys.stderr)
        print("Run setup.sh and make sure Ollama is running.", file=sys.stderr)
        sys.exit(1)

    # Greeting in the chosen voice.
    try:
        tts.speak(f"{voice.name} online. Star Citizen copilot at your service.")
    except Exception:
        pass

    run_loop(stt, brain, tts, voice, cfg, wake_mode)


if __name__ == "__main__":
    main()
