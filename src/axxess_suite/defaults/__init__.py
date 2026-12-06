"""Model defaults and the env vocabulary shared by every suite product. Standard library only."""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

MODELS_JSON = Path(__file__).parent / "models.json"


@lru_cache(maxsize=None)
def models() -> dict:
    """The parsed defaults/models.json."""
    return json.loads(MODELS_JSON.read_text(encoding="utf-8"))


def env_first(*names: str) -> str | None:
    """The value of the first name that is set (an empty string counts as set), else None."""
    for name in names:
        if name in os.environ:
            return os.environ[name]
    return None


def paid_models_enabled() -> bool:
    """True when AXXESS_SUITE_PAID_MODELS, or one of its old names, turns paid providers on.

    Old names, kept as aliases: CALLISMATIC_PAID_FALLBACK (1/true/yes) and
    AXXESS_AI_PAID_PROVIDERS (enabled). The first one that is set decides.
    """
    paid = models()["paid_models"]
    value = env_first(paid["env"], *paid["aliases"])
    return (value or "").strip().lower() in paid["enabled_values"]
