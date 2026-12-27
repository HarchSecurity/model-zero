
"""Per-customer response watermarking (traitor tracing).

HARCH-ZERO is proprietary: weights never leave Harch infrastructure, and
every response served through the gateway carries an invisible watermark
that identifies the customer (API key) it was produced for. If a customer
redistributes outputs — or a leaked transcript surfaces anywhere — the
watermark proves the text came from our gateway and traces the leak to a
specific key.

Design:
  - The gateway holds a signing secret. A customer's token is
    HMAC-SHA256(secret, customer_id)[:8] — 8 hex chars, unique per customer,
    unforgeable without the secret.
  - The token is encoded with Unicode tag characters (U+E0000 block),
    which are invisible in virtually every renderer, and embedded
    redundantly at deterministic word boundaries so partial quotes still
    decode.
  - `verify()` extracts the strongest token (mode over recovered copies)
    and looks it up in the issued-customer registry.

Limits (stated honestly): a determined attacker who filters the entire
U+E0000 block can strip the watermark; like all watermarking this raises
the cost of leaks, it cannot make them impossible.
"""
from __future__ import annotations

import collections
import hashlib
import hmac

_TAG_BASE = 0xE0000  # Unicode Tags block start
_TOKEN_LEN = 8       # hex chars in a customer token
_MIN_WORDS = 12      # below this, watermarking is skipped (too little room)


def _token_for(customer_id: str, secret: str) -> str:
    """Derive the 8-hex-char watermark token for a customer."""
    digest = hmac.new(secret.encode(), customer_id.encode(),
                      hashlib.sha256).hexdigest()
    return digest[:_TOKEN_LEN]


def _encode_tag(text: str) -> str:
    """Encode ASCII text as invisible Unicode tag characters."""
    return "".join(chr(_TAG_BASE + ord(c)) for c in text)


def _decode_tag(text: str) -> str:
    """Recover ASCII text from tag characters (non-tag chars are dropped)."""
    return "".join(chr(ord(c) - _TAG_BASE)
                   for c in text if _TAG_BASE <= ord(c) < _TAG_BASE + 0x80)


class Watermarker:
    """Embeds and verifies per-customer watermarks in response text."""

    def __init__(self, secret: str,
                 customers: dict[str, str] | None = None) -> None:
        """`customers` maps token -> customer_id (the issued-key registry)."""
        self._secret = secret
        self._customers = dict(customers or {})

    # ------------------------------------------------------------ issuing

    def token(self, customer_id: str) -> str:
        """The watermark token for a customer (register on first use)."""
        tok = _token_for(customer_id, self._secret)
        self._customers[tok] = customer_id
        return tok

    # ------------------------------------------------------------ embedding

    def mark(self, text: str, customer_id: str) -> str:
        """Return `text` with an invisible watermark for `customer_id`.

        The token is embedded twice (start third / end third) so a partial
        quote that keeps either half still decodes. Text is unchanged when
        rendered; stripping the tag chars recovers the original exactly.
        """
        words = text.split(" ")
        if len(words) < _MIN_WORDS:
            return text
        tag = _encode_tag(self.token(customer_id))
        a = max(1, len(words) // 3)
        b = max(a + 1, (2 * len(words)) // 3)
        return (" ".join(words[:a]) + tag + " " + " ".join(words[a:b])
                + tag + " " + " ".join(words[b:]))

    # ------------------------------------------------------------ verifying

    def verify(self, text: str) -> str | None:
        """Return the customer_id the text is watermarked for, else None.

        Decodes every tag run in `text`, keeps well-formed tokens, and
        returns the customer of the most frequent one (mode), so a single
        false-positive tag run cannot misattribute a leak.
        """
        runs: list[str] = []
        current: list[str] = []
        for ch in text:
            if _TAG_BASE <= ord(ch) < _TAG_BASE + 0x80:
                current.append(ch)
            elif current:
                runs.append("".join(current))
                current = []
        if current:
            runs.append("".join(current))

        tokens = [t for t in (_decode_tag(r) for r in runs)
                  if len(t) == _TOKEN_LEN
                  and all(c in "0123456789abcdef" for c in t)
                  and t in self._customers]
        if not tokens:
            return None
        best = collections.Counter(tokens).most_common(1)[0][0]
        return self._customers[best]

    def is_watermarked(self, text: str) -> bool:
        return self.verify(text) is not None
