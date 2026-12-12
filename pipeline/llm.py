"""LLM brain for SC Copilot — talks to a local Ollama server.

The system prompt is assembled from:
    sc_brain/system_prompt.md   (base copilot instructions)
    sc_brain/reference_data.md  (ships / weapons / ores / vendors / rep / controls)
    sc_brain/patch_notes.md     (current + recent patch context)
plus the active voice's personality modifier (appended at the end).

Responses are streamed so the caller can start speaking the first sentence
before the whole answer is generated (lower perceived latency).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, List, Optional

try:
    import ollama
except Exception as exc:  # pragma: no cover
    ollama = None
    _OLLAMA_IMPORT_ERROR = exc
else:
    _OLLAMA_IMPORT_ERROR = None


@dataclass
class LLMConfig:
    ollama_url: str = "http://localhost:11434"
    model: str = "llama3.1:8b"
    temperature: float = 0.7
    max_tokens: int = 512
    use_reference_data: bool = True
    use_patch_notes: bool = True


class SCBrain:
    """Loads the SC knowledge files and queries Ollama with them in context."""

    def __init__(self, config: LLMConfig, brain_dir: Path):
        if ollama is None:
            raise RuntimeError(
                "The `ollama` Python package is not installed. "
                f"Original error: {_OLLAMA_IMPORT_ERROR}"
            )
        self.cfg = config
        self.brain_dir = Path(brain_dir)
        self._system_template = self._read("system_prompt.md")
        self._reference = self._read("reference_data.md") if config.use_reference_data else ""
        self._patches = self._read("patch_notes.md") if config.use_patch_notes else ""
        # Host can be passed to the client so it talks to the configured URL.
        self.client = ollama.Client(host=config.ollama_url)
        self.history: List[dict] = []

    # ------------------------------------------------------------------ #
    def _read(self, name: str) -> str:
        path = self.brain_dir / name
        if not path.exists():
            return ""
        return path.read_text(encoding="utf-8").strip()

    def build_system_prompt(self, voice_modifier: str = "") -> str:
        """Assemble the full system prompt with reference data + voice persona."""
        parts = [self._system_template]
        if self._reference:
            parts.append(
                "\n\n=== STAR CITIZEN REFERENCE DATA (authoritative for this build) ===\n"
                + self._reference
            )
        if self._patches:
            parts.append(
                "\n\n=== RECENT PATCH NOTES ===\n" + self._patches
            )
        parts.append(
            "\n\n=== YOUR VOICE / PERSONALITY ===\n"
            + (voice_modifier or "You are a helpful Star Citizen copilot.")
        )
        return "\n".join(p for p in parts if p)

    # ------------------------------------------------------------------ #
    def reset(self):
        self.history = []

    def ask(self, user_text: str, voice_modifier: str = "") -> Iterator[str]:
        """Yield response text chunks (streamed) for the user's question."""
        system = self.build_system_prompt(voice_modifier)
        messages = [{"role": "system", "content": system}]
        messages.extend(self.history[-8:])  # keep a short rolling window
        messages.append({"role": "user", "content": user_text})

        stream = self.client.chat(
            model=self.cfg.model,
            messages=messages,
            stream=True,
            options={
                "temperature": self.cfg.temperature,
                "num_predict": self.cfg.max_tokens,
            },
        )
        collected: List[str] = []
        for part in stream:
            chunk = (part.get("message") or {}).get("content", "") if isinstance(part, dict) \
                else getattr(getattr(part, "message", None), "content", "")
            if chunk:
                collected.append(chunk)
                yield chunk

        # Commit the turn to history only after it completed.
        self.history.append({"role": "user", "content": user_text})
        self.history.append({"role": "assistant", "content": "".join(collected)})

    def health_check(self) -> bool:
        """Return True if the Ollama server is reachable and the model exists."""
        try:
            models = self.client.list()
        except Exception:
            return False
        try:
            def _name(m):
                if isinstance(m, dict):
                    return m.get("model") or m.get("name") or ""
                return getattr(m, "model", None) or getattr(m, "name", "") or ""
            names = [_name(m) for m in (models.get("models", []) if isinstance(models, dict) else models)]
        except Exception:
            return True  # server reachable, model listing shape unknown
        target = self.cfg.model
        return any(n == target or n.split(":")[0] == target.split(":")[0] for n in names)
