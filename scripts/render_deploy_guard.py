"""Refuse a Render deploy whose target does not match its stage. Used by render-deploy.yml.

    PYTHONPATH=src python scripts/render_deploy_guard.py --stage staging --url https://x-staging.onrender.com

- staging (or development): the service URL must not be a production identifier.
- production: the service URL must be a production host from defaults/prod_registry.json, so a
  production run can never be pointed at a staging service by mistake.
- The deploy hook, when given, must be a Render deploy hook URL (https://api.render.com/deploy/...),
  so the secret is never sent anywhere else. Its value is never printed.

Exit 0 when the deploy may go ahead, 1 with a reason otherwise. Standard library only.
"""

from __future__ import annotations

import argparse
import sys
from urllib.parse import urlsplit

from axxess_suite.registry import is_production_identifier, registry

HOOK_HOST = "api.render.com"
HOOK_PATH_PREFIX = "/deploy/"


def check(stage: str, url: str, hook: str | None = None) -> list[str]:
    """The reasons this deploy must not run; empty when it may."""
    problems: list[str] = []
    spec = registry()["stage"]
    stage = spec["aliases"].get(stage.strip().lower(), stage.strip().lower())
    if stage not in spec["values"]:
        return [f"unknown stage {stage!r}"]

    parts = urlsplit(url.strip())
    if parts.scheme != "https" or not parts.hostname:
        problems.append("service-url must be an https URL")
    elif stage == "production":
        if parts.hostname not in registry()["production_hosts"]:
            problems.append(f"{parts.hostname} is not a production host in prod_registry.json")
    elif is_production_identifier(url):
        problems.append(f"a {stage} deploy targets the production host {parts.hostname}")

    if hook is not None:
        hook_parts = urlsplit(hook.strip())
        if (
            hook_parts.scheme != "https"
            or hook_parts.hostname != HOOK_HOST
            or not hook_parts.path.startswith(HOOK_PATH_PREFIX)
        ):
            problems.append("the deploy hook is not a Render deploy hook URL (value not shown)")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stage", required=True)
    parser.add_argument("--url", required=True, help="the service's public URL")
    parser.add_argument("--hook-env", help="name of the env var holding the deploy hook URL")
    args = parser.parse_args(argv)

    hook = None
    if args.hook_env:
        import os

        hook = os.environ.get(args.hook_env, "")
    problems = check(args.stage, args.url, hook)
    for problem in problems:
        print(f"::error::{problem}")
    if not problems:
        print(f"ok: {args.stage} deploy to {urlsplit(args.url).hostname}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
