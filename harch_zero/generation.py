
"""Safe generation engine — every completion passes the protection layer."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from .config import ProtectionConfig
from .protection.canary import CanaryGuard
from .protection.exfil_filter import ExfilFilter
from .protection.injection_shield import InjectionShield

CompleteFn = Callable[[str], str]


@dataclass
class ChatResult:
    text: str
    blocked: bool = False
    findings: list[dict] = field(default_factory=list)


class SafeEngine:
    """Wraps any completion function with the HARCH-ZERO protection layer.

    `complete_fn` receives the *fully rendered* prompt and returns raw text.
    This keeps the engine testable without a GPU (see tests/test_protection.py).
    """

    def __init__(self, complete_fn: CompleteFn) -> None:
        self.complete_fn = complete_fn

    def generate(
        self,
        system: str,
        user: str,
        complete_fn: CompleteFn | None = None,
        protection: ProtectionConfig | None = None,
    ) -> ChatResult:
        cfg = protection or ProtectionConfig.default()
        findings: list[dict] = []

        guard = CanaryGuard.generate(cfg.canary_count)
        shield = InjectionShield(threshold=cfg.injection_threshold)
        exfil = ExfilFilter(allowlist=cfg.egress_allowlist)

        safe_system = guard.embed(system) if cfg.canary_count > 0 else system
        screened_user, risk = shield.screen(user)
        if risk >= cfg.injection_threshold:
            findings.append({"type": "injection", "risk": round(risk, 3)})

        raw = (complete_fn or self.complete_fn)(safe_system + "\n\n" + screened_user)

        leaked = guard.scan(raw)
        if leaked:
            findings.append({"type": "canary_leak", "canaries": leaked})

        clean, secret_hits, bad_urls = raw, [], []
        if cfg.redact_secrets:
            clean, secret_hits = exfil.redact(raw)
            if secret_hits:
                findings.append({"type": "secret", "hits": secret_hits})
            bad_urls = exfil.check_urls(raw)
            if bad_urls:
                findings.append({"type": "egress", "urls": bad_urls})

        blocked = bool(cfg.block_on_canary and leaked)
        text = "[blocked: protection layer] " + " ".join(
            f"{f['type']};" for f in findings
        ) if blocked else clean

        # Proprietary-model tracing: mark every served response for the
        # requesting customer (no-op unless watermarking is configured).
        if cfg.watermark and cfg.watermark_customer and not blocked:
            from .protection.watermark import Watermarker
            text = Watermarker(cfg.watermark_secret).mark(
                text, cfg.watermark_customer)

        return ChatResult(text=text, blocked=blocked, findings=findings)
