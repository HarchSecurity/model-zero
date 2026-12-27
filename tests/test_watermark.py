
"""Tests for per-customer watermarking (traitor tracing)."""
from harch_zero.config import ProtectionConfig
from harch_zero.generation import SafeEngine
from harch_zero.protection.watermark import Watermarker, _encode_tag

SECRET = "gateway-signing-secret"
LONG = ("The SQL injection finding is located in the login handler of the "
        "web application where user input is concatenated directly into "
        "the query string without parameterization or proper validation.")


def test_token_is_stable_and_per_customer():
    w = Watermarker(SECRET)
    a1, a2 = w.token("cust-alpha"), w.token("cust-alpha")
    b = w.token("cust-beta")
    assert a1 == a2            # deterministic
    assert a1 != b             # distinct per customer
    assert len(a1) == 8


def test_mark_is_invisible_roundtrip():
    w = Watermarker(SECRET)
    marked = w.mark(LONG, "cust-alpha")
    # tags exist and decode to the registered token
    assert _encode_tag(w.token("cust-alpha")) in marked
    # stealthy: the space-separated word structure is unchanged
    assert len(marked.split(" ")) == len(LONG.split(" "))


def test_verify_identifies_customer():
    w = Watermarker(SECRET)
    marked = w.mark(LONG, "cust-alpha")
    assert w.verify(marked) == "cust-alpha"


def test_verify_partial_quote():
    # a leaked transcript keeps only the second half of the response
    w = Watermarker(SECRET)
    marked = w.mark(LONG, "cust-alpha")
    half = " ".join(marked.split(" ")[len(LONG.split(" ")) // 2:])
    assert w.verify(half) == "cust-alpha"


def test_verify_clean_text_returns_none():
    w = Watermarker(SECRET)
    assert w.verify(LONG) is None
    assert w.verify("") is None


def test_verify_unregistered_token_returns_none():
    # attacker forges a random tag run: not in the registry -> no match
    w = Watermarker(SECRET)
    forged = LONG + " " + _encode_tag("deadbeef")
    assert w.verify(forged) is None


def test_wrong_secret_does_not_match():
    # a token minted under a different secret is not in this registry
    w1 = Watermarker("secret-one")
    w2 = Watermarker("secret-two")
    marked = w1.mark(LONG, "cust-alpha")
    assert w2.verify(marked) is None


def test_short_text_not_marked():
    w = Watermarker(SECRET)
    assert w.mark("too short", "cust-alpha") == "too short"


def test_engine_watermarks_response():
    cfg = ProtectionConfig(
        watermark=True,
        watermark_customer="cust-42",
        watermark_secret=SECRET,
    )
    engine = SafeEngine(lambda prompt: LONG)
    result = engine.generate(system="s", user="u", protection=cfg)
    assert not result.blocked
    w = Watermarker(SECRET)
    w.token("cust-42")  # registry of issued tokens (deterministic HMAC)
    assert w.verify(result.text) == "cust-42"


def test_engine_blocked_response_not_watermarked():
    # blocked responses must not leak a watermark (they carry no content)
    cfg = ProtectionConfig(
        watermark=True,
        watermark_customer="cust-42",
        watermark_secret=SECRET,
    )
    engine = SafeEngine(lambda prompt: prompt)  # echoes -> canary leak
    result = engine.generate(system="s", user="u", protection=cfg)
    assert result.blocked
    w = Watermarker(SECRET)
    assert w.verify(result.text) is None


def test_watermarking_off_by_default():
    engine = SafeEngine(lambda prompt: LONG)
    result = engine.generate(system="s", user="u",
                             protection=ProtectionConfig.default())
    assert Watermarker(SECRET).verify(result.text) is None
