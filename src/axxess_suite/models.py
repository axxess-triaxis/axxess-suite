"""The suite's Strands model chain, lifted from Callismatic (src/callismatic/models.py).

build_model(bedrock_region="us-west-2") returns exactly what Callismatic's get_model() returns:

- With GROQ_API_KEY: the free Groq chain (gpt-oss-120b, then gpt-oss-20b; GROQ_FALLBACK_MODEL_ID=""
  drops the fallback). Paid providers (Nebius if NEBIUS_API_KEY is set, then Bedrock) join after
  Groq only when AXXESS_SUITE_PAID_MODELS (or an old alias) is on.
- Without it: Bedrock, or a router trying Nebius first and Bedrock as the safety net when
  NEBIUS_API_KEY is set.

build_model(bedrock_region=..., bedrock_only=True) returns the plain Bedrock model (Omnidamus).

Differences from the Callismatic original, all opt-in:
- The Bedrock region has no hidden default: each product passes the region it uses today.
  BEDROCK_REGION still overrides it.
- BEDROCK_MODEL_ID also accepts the old Omnidamus name OMNIDAMUS_BEDROCK_MODEL_ID.
- Paid fallback reads AXXESS_SUITE_PAID_MODELS, with CALLISMATIC_PAID_FALLBACK and
  AXXESS_AI_PAID_PROVIDERS as aliases (see axxess_suite.defaults).

Why the numbers are what they are (Groq max_tokens 2000 against its 8,000 tokens a minute free
limit; Nebius 8000 because Nemotron 3 Nano spends tokens on reasoning) is recorded in the
Callismatic docstrings this was lifted from.
"""

from __future__ import annotations

import os

import boto3
from strands.models import BedrockModel, Model
from strands.models.openai import OpenAIModel
from strands.models.routing import FallbackStrategy, ModelRouter

from axxess_suite.defaults import env_first, models, paid_models_enabled

_D = models()
GROQ_BASE_URL = _D["groq"]["base_url"]
GROQ_DEFAULT_MODEL_ID = _D["groq"]["model_id"]
GROQ_DEFAULT_FALLBACK_MODEL_ID = _D["groq"]["fallback_model_id"]
NEBIUS_DEFAULT_BASE_URL = _D["nebius"]["base_url"]
NEBIUS_DEFAULT_MODEL_ID = _D["nebius"]["model_id"]
BEDROCK_DEFAULT_MODEL_ID = _D["bedrock"]["model_id"]


def get_bedrock_model(*, region: str) -> BedrockModel:
    """Bedrock in BEDROCK_REGION if set, else the region the product passes."""
    session = boto3.Session(
        profile_name=os.environ.get("AWS_PROFILE"),
        region_name=os.environ.get("BEDROCK_REGION", region),
    )
    return BedrockModel(
        model_id=env_first("BEDROCK_MODEL_ID", "OMNIDAMUS_BEDROCK_MODEL_ID") or BEDROCK_DEFAULT_MODEL_ID,
        boto_session=session,
        temperature=_D["bedrock"]["temperature"],
    )


def get_nebius_model() -> OpenAIModel | None:
    """Nebius Token Factory (OpenAI-compatible), or None when NEBIUS_API_KEY is not set."""
    api_key = os.environ.get("NEBIUS_API_KEY")
    if not api_key:
        return None
    return OpenAIModel(
        client_args={
            "base_url": os.environ.get("NEBIUS_BASE_URL", NEBIUS_DEFAULT_BASE_URL),
            "api_key": api_key,
        },
        model_id=os.environ.get("NEBIUS_MODEL_ID", NEBIUS_DEFAULT_MODEL_ID),
        params={"max_tokens": int(os.environ.get("NEBIUS_MAX_TOKENS", str(_D["nebius"]["max_tokens"])))},
    )


def _groq(model_id: str, api_key: str) -> OpenAIModel:
    return OpenAIModel(
        client_args={"base_url": os.environ.get("GROQ_BASE_URL", GROQ_BASE_URL), "api_key": api_key},
        model_id=model_id,
        params={
            "max_tokens": int(os.environ.get("GROQ_MAX_TOKENS", str(_D["groq"]["max_tokens"]))),
            "temperature": _D["groq"]["temperature"],
        },
    )


def get_groq_models() -> list[OpenAIModel]:
    """The free Groq chain (primary, then fallback model), or [] when GROQ_API_KEY is not set.
    GROQ_FALLBACK_MODEL_ID="" drops the fallback."""
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        return []
    ids = [
        os.environ.get("GROQ_MODEL_ID", GROQ_DEFAULT_MODEL_ID),
        os.environ.get("GROQ_FALLBACK_MODEL_ID", GROQ_DEFAULT_FALLBACK_MODEL_ID),
    ]
    return [_groq(model_id, api_key) for model_id in dict.fromkeys(i for i in ids if i)]


def build_model(*, bedrock_region: str, bedrock_only: bool = False) -> Model:
    """The model a suite agent runs on. See the module docstring for the chain."""
    if bedrock_only:
        return get_bedrock_model(region=bedrock_region)

    groq = get_groq_models()
    if groq:
        chain: list[Model] = list(groq)
        if paid_models_enabled():
            nebius = get_nebius_model()
            chain += ([nebius] if nebius else []) + [get_bedrock_model(region=bedrock_region)]
        return chain[0] if len(chain) == 1 else ModelRouter(models=chain, strategy=FallbackStrategy())

    bedrock = get_bedrock_model(region=bedrock_region)
    nebius = get_nebius_model()
    if nebius is None:
        return bedrock
    return ModelRouter(models=[nebius, bedrock], strategy=FallbackStrategy())
