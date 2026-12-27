
"""HARCH-ZERO — Harch Security foundation model package."""

from .config import BASE_MODEL_ID, MAX_CONTEXT, ProtectionConfig  # noqa: F401
from .model import HarchModel, load_model  # noqa: F401

__version__ = "0.1.0"


def __getattr__(name):  # lazy CLI import (keeps `import harch_zero` cheap)
    if name == "cli":
        from . import cli
        return cli
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

