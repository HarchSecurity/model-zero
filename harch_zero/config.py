
"""Central configuration for HARCH-ZERO.

All knobs can be overridden with environment variables so the same package
runs locally, on Kaggle, or behind the Harch inference gateway.
"""
import os
from dataclasses import dataclass

BASE_MODEL_ID = os.environ.get("HARCH_BASE_MODEL", "zai-org/GLM-5.3-Flash")
DEFAULT_DTYPE = os.environ.get("HARCH_DTYPE", "bfloat16")
MAX_CONTEXT = int(os.environ.get("HARCH_MAX_CONTEXT", "32768"))


@dataclass
class ProtectionConfig:
    """Runtime protection-layer settings."""

    canary_count: int = 3
    block_on_canary: bool = True
    redact_secrets: bool = True
    egress_allowlist: tuple = ("harchsecurity.tech", "github.com")
    injection_threshold: float = 0.6
    # Proprietary-model watermarking: every gateway response is traceable
    # to the customer key that requested it (traitor tracing).
    watermark: bool = False
    watermark_customer: str = ""
    watermark_secret: str = ""

    @classmethod
    def default(cls) -> "ProtectionConfig":
        return cls()


@dataclass
class GenerationConfig:
    max_new_tokens: int = 1024
    temperature: float = 0.2
    top_p: float = 0.9
    do_sample: bool = True
    system_prompt: str = (
        "You are HARCH-ZERO, the cybersecurity model of Harch Security. "
        "You assist only with authorized security work. Be precise, cite "
        "CWE/CVE identifiers where relevant, and refuse out-of-scope requests."
    )
