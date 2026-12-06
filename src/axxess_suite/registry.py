"""The production-identifier registry (defaults/prod_registry.json). Standard library only.

A staging or development run must never point at a production host or the production STILL
bus. Products call ``require_not_production`` on the URLs and ARNs they were configured with.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

REGISTRY_JSON = Path(__file__).parent / "defaults" / "prod_registry.json"


class ProductionIdentifierError(RuntimeError):
    """A non-production run was configured with a production identifier."""


@lru_cache(maxsize=None)
def registry() -> dict:
    """The parsed defaults/prod_registry.json."""
    return json.loads(REGISTRY_JSON.read_text(encoding="utf-8"))


def _host(value: str) -> str:
    text = value.strip().lower()
    if "://" in text:
        return (urlsplit(text).hostname or "").rstrip(".")
    return text.split("/", 1)[0].split(":", 1)[0].rstrip(".")


def is_production_identifier(value: str | None) -> bool:
    """True if ``value`` is a production STILL bus ARN, or a URL or host on a production host."""
    if not value or not value.strip():
        return False
    reg = registry()
    text = value.strip()
    if text in reg["still"]["prod_bus_arns"]:
        return True
    if text.startswith("arn:aws:events:") and text.endswith(":event-bus/" + reg["still"]["prod_bus_name"]):
        return True
    return _host(text) in reg["production_hosts"]


def require_not_production(stage: str, **values: str | None) -> None:
    """Raise if ``stage`` is not production and any named value is a production identifier.

    >>> require_not_production("staging", AXXESS_MCP_URL="https://axxess-landing-staging.onrender.com/api/agents/mcp")
    """
    if stage == "production":
        return
    bad = sorted(name for name, value in values.items() if is_production_identifier(value))
    if bad:
        raise ProductionIdentifierError(
            f"A {stage} run is configured with production identifiers: {', '.join(bad)}"
        )
