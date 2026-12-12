"""SC Copilot v1 pipeline package.

Modules:
    stt            Speech-to-text via faster-whisper (local).
    llm            Chat with a local Ollama model, SC system prompt + reference context.
    tts            Text-to-speech via Piper (local), multiple voices.
    voice_selector Load voice personalities from voices/voice_registry.yaml.
"""

__all__ = ["stt", "llm", "tts", "voice_selector"]
