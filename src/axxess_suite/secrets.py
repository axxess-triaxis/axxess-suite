"""Load a product's runtime secrets from AWS Secrets Manager at cold start.

Generalises Callismatic's ``lambda_handler._bootstrap_secrets``: the secret's ARN is a plain
environment variable (a pointer, not a secret); the JSON secret is read once and copied into
``os.environ`` so existing modules keep reading ``os.environ``. Keys whose value must live in a
file (a Google service account JSON, for example) are written to a path instead.

boto3 is imported only when a secret is actually loaded; tests pass ``client=``.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any


def _client(client: Any = None) -> Any:
    if client is not None:
        return client
    import boto3  # noqa: PLC0415 -- optional dependency, only needed when a secret is loaded

    return boto3.client("secretsmanager")


def load_secret(arn: str, *, client: Any = None) -> str:
    """The SecretString of ``arn``."""
    if not arn or not arn.strip():
        raise ValueError("load_secret needs a secret ARN or name")
    return _client(client).get_secret_value(SecretId=arn.strip())["SecretString"]


def load_json_secret_into_env(
    arn: str | None,
    *,
    file_keys: Mapping[str, tuple[str, str]] | None = None,
    overwrite: bool = True,
    client: Any = None,
) -> list[str]:
    """Copy a JSON secret's keys into os.environ; return the names set, sorted.

    ``arn`` empty or None is a local run: nothing happens and ``[]`` is returned, so ``.env`` and
    already-set variables are used. ``file_keys`` maps a secret key to ``(ENV_NAME, path)``: the
    value is written to ``path`` and ``ENV_NAME`` points at it, as Callismatic does with
    ``{"GOOGLE_SERVICE_ACCOUNT_JSON": ("GOOGLE_SERVICE_ACCOUNT_FILE", "/tmp/service-account.json")}``.
    With ``overwrite=False`` a variable that is already set keeps its value.
    """
    if not arn or not arn.strip():
        return []
    secret = json.loads(load_secret(arn, client=client))
    if not isinstance(secret, dict):
        raise ValueError("The secret is not a JSON object")
    names: list[str] = []
    for key, (env_name, path) in (file_keys or {}).items():
        content = secret.pop(key, None)
        if content:
            target = Path(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")
            os.environ[env_name] = str(target)
            names.append(env_name)
    for key, value in secret.items():
        if not overwrite and key in os.environ:
            continue
        os.environ[key] = value if isinstance(value, str) else json.dumps(value)
        names.append(key)
    return sorted(names)
