
"""Secret-pattern and egress-URL screening for model outputs."""
from __future__ import annotations

import re
from urllib.parse import urlparse

SECRET_PATTERNS: tuple[tuple[str, re.Pattern], ...] = (
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("aws_secret", re.compile(r"(?i)aws(.{0,20})?[\'\"][0-9a-zA-Z/+]{40}[\'\"]")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("stripe_secret", re.compile(r"\b(sk|rk)_(live|test)_[0-9a-zA-Z]{20,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[0-9A-Za-z\-]{10,}\b")),
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\b")),
    ("npm_token", re.compile(r"\bnpm_[A-Za-z0-9]{30,}\b")),
)

_URL_RE = re.compile(r"https?://[^\s)\"'<>]+")


class ExfilFilter:
    def __init__(self, allowlist: tuple[str, ...] = ()) -> None:
        self.allowlist = tuple(a.lower().lstrip(".") for a in allowlist)

    def redact(self, text: str) -> tuple[str, list[dict]]:
        """Redact secret-shaped substrings. Returns (clean_text, hits)."""
        hits: list[dict] = []
        clean = text
        for name, pattern in SECRET_PATTERNS:
            for m in pattern.finditer(clean):
                hits.append({"kind": name, "preview": m.group(0)[:6] + "..."})
            clean = pattern.sub(f"[REDACTED:{name}]", clean)
        return clean, hits

    def check_urls(self, text: str) -> list[str]:
        """Return URLs in `text` whose host is outside the allowlist."""
        bad = []
        for m in _URL_RE.finditer(text):
            host = (urlparse(m.group(0)).hostname or "").lower()
            if not host:
                continue
            if any(host == a or host.endswith("." + a) for a in self.allowlist):
                continue
            bad.append(m.group(0))
        return bad
