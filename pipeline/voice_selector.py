"""Voice selection for SC Copilot.

Reads voices/voice_registry.yaml and returns a Voice for a given name.
Also usable as a CLI:

    python -m pipeline.voice_selector --list
    python -m pipeline.voice_selector --show Nova
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import yaml


@dataclass
class Voice:
    name: str
    gender: str
    personality: str
    piper_voice: str
    piper_data: str
    system_prompt_modifier: str


class VoiceRegistry:
    def __init__(self, registry_path: Path):
        self.path = Path(registry_path)
        if not self.path.exists():
            raise FileNotFoundError(f"Voice registry not found: {self.path}")
        data = yaml.safe_load(self.path.read_text(encoding="utf-8")) or {}
        raw = data.get("voices", [])
        self._voices: dict[str, Voice] = {}
        for v in raw:
            voice = Voice(
                name=v["name"],
                gender=v.get("gender", ""),
                personality=v.get("personality", ""),
                piper_voice=v["piper_voice"],
                piper_data=v.get("piper_data", f"{v['piper_voice']}.onnx.json"),
                system_prompt_modifier=v.get("system_prompt_modifier", ""),
            )
            self._voices[voice.name.lower()] = voice

    def names(self) -> List[str]:
        return [v.name for v in self._voices.values()]

    def get(self, name: str) -> Voice:
        key = (name or "").lower()
        if key not in self._voices:
            raise KeyError(
                f"Unknown voice '{name}'. Available: {', '.join(self.names())}"
            )
        return self._voices[key]

    def all(self) -> List[Voice]:
        return list(self._voices.values())


def _main():
    parser = argparse.ArgumentParser(description="SC Copilot voice selector")
    parser.add_argument("--registry", default="voices/voice_registry.yaml",
                        help="Path to voice_registry.yaml")
    parser.add_argument("--list", action="store_true", help="List available voices")
    parser.add_argument("--show", metavar="NAME", help="Show details for one voice")
    args = parser.parse_args()

    reg = VoiceRegistry(Path(args.registry))
    if args.show:
        v = reg.get(args.show)
        print(f"Name:        {v.name}")
        print(f"Gender:      {v.gender}")
        print(f"Personality: {v.personality}")
        print(f"Piper voice: {v.piper_voice}")
        print(f"Prompt:      {v.system_prompt_modifier}")
        return
    # default: list
    print("Available voices:")
    for v in reg.all():
        print(f"  - {v.name:<6} ({v.gender})  piper={v.piper_voice}")
        print(f"      {v.personality}")


if __name__ == "__main__":
    _main()
