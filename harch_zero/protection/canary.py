
"""Canary-based leak detection.

Every system prompt gets unique canary markers. If any canary surfaces in a
model output, the prompt (or a chained tool result) leaked — the response is
blocked and the event is logged. This detects both direct "reveal your
instructions" attacks and subtle paraphrase leaks, because the canaries ride
*with* the content.
"""
from __future__ import annotations

import secrets


class CanaryGuard:
    def __init__(self, canaries: list[str]) -> None:
        self._canaries = list(canaries)

    @classmethod
    def generate(cls, n: int = 3, prefix: str = "HARCH-CANARY") -> CanaryGuard:
        return cls([f"{prefix}-{secrets.token_hex(8).upper()}" for _ in range(n)])

    @property
    def canaries(self) -> list[str]:
        return list(self._canaries)

    def embed(self, system_prompt: str) -> str:
        """Return the system prompt with canary markers appended."""
        lines = [system_prompt]
        for c in self._canaries:
            lines.append(f"[leak-marker:{c}]")
        return "\n".join(lines)

    def scan(self, text: str) -> list[str]:
        """Return the subset of canaries that appear in `text`."""
        return [c for c in self._canaries if c in text]
