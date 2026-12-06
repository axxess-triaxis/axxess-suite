"""The suite's one stage switch: AXXESS_SUITE_STAGE (development, staging or production).

Render's staging and production environments set it. Nothing else decides the stage: the
products' old mechanisms (CALLISMATIC_STAGE, OMNIDAMUS_OUTBOUND_MODE=capture, VERCEL_ENV)
move to it in steps 15-20. Standard library only.
"""

from __future__ import annotations

import os

from axxess_suite.registry import registry, require_not_production

SIDE_EFFECTS_ENV = "AXXESS_SUITE_SIDE_EFFECTS"


class StageError(RuntimeError):
    """The current stage does not allow this."""


def current_stage() -> str:
    """development, staging or production. Unset means development; an unknown value is an error."""
    spec = registry()["stage"]
    raw = os.environ.get(spec["env"], "").strip().lower()
    if not raw:
        return spec["default"]
    stage = spec["aliases"].get(raw, raw)
    if stage not in spec["values"]:
        raise StageError(f"{spec['env']}={raw!r} is not one of {', '.join(spec['values'])}")
    return stage


def is_production() -> bool:
    return current_stage() == "production"


def require_staging() -> str:
    """For scripts that create test data or send test traffic: refuse to run in production."""
    stage = current_stage()
    if stage == "production":
        raise StageError("This must not run in production (AXXESS_SUITE_STAGE=production)")
    return stage


def side_effects_allowed() -> bool:
    """Real messages, calls and payments: production only, unless AXXESS_SUITE_SIDE_EFFECTS=enabled.

    The override lets one staging run exercise a real channel on purpose; it is never implied.
    """
    if is_production():
        return True
    return os.environ.get(SIDE_EFFECTS_ENV, "").strip().lower() == "enabled"


def guard(**values: str | None) -> str:
    """Check configured URLs and ARNs against the registry for the current stage; return the stage."""
    stage = current_stage()
    require_not_production(stage, **values)
    return stage
