"""Ported from callismatic:tests/test_models.py, with build_model(bedrock_region="us-west-2")
standing in for Callismatic's get_model(), plus the suite's additions."""

import pytest
from strands.models import BedrockModel
from strands.models.openai import OpenAIModel
from strands.models.routing import ModelRouter

from axxess_suite import models

REGION = "us-west-2"  # Callismatic's effective default today

ENV = (
    "GROQ_API_KEY", "GROQ_MODEL_ID", "GROQ_FALLBACK_MODEL_ID", "GROQ_MAX_TOKENS", "GROQ_BASE_URL",
    "NEBIUS_API_KEY", "NEBIUS_MODEL_ID", "NEBIUS_BASE_URL", "NEBIUS_MAX_TOKENS",
    "AXXESS_SUITE_PAID_MODELS", "CALLISMATIC_PAID_FALLBACK", "AXXESS_AI_PAID_PROVIDERS",
    "BEDROCK_REGION", "BEDROCK_MODEL_ID", "OMNIDAMUS_BEDROCK_MODEL_ID", "AWS_PROFILE",
)


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    # A real key or profile in the developer's shell must not change what these tests test.
    # No named AWS profile: building a BedrockModel never needs credentials until a call is made.
    for name in ENV:
        monkeypatch.delenv(name, raising=False)


def test_plain_bedrock_when_nebius_unset():
    result = models.build_model(bedrock_region=REGION)
    assert isinstance(result, BedrockModel)
    assert not isinstance(result, ModelRouter)


def test_get_nebius_model_returns_none_when_unset():
    assert models.get_nebius_model() is None


def test_get_nebius_model_configured_correctly(monkeypatch):
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key-not-real")
    nebius = models.get_nebius_model()
    assert isinstance(nebius, OpenAIModel)
    assert nebius.client_args["api_key"] == "test-key-not-real"
    assert nebius.client_args["base_url"] == models.NEBIUS_DEFAULT_BASE_URL
    assert nebius.config["model_id"] == models.NEBIUS_DEFAULT_MODEL_ID
    assert nebius.config["params"]["max_tokens"] == 8000


def test_get_nebius_model_respects_overrides(monkeypatch):
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key-not-real")
    monkeypatch.setenv("NEBIUS_MODEL_ID", "nvidia/nemotron-3-super-120b-a12b")
    monkeypatch.setenv("NEBIUS_BASE_URL", "https://example.invalid/v1/")
    monkeypatch.setenv("NEBIUS_MAX_TOKENS", "500")
    nebius = models.get_nebius_model()
    assert nebius.config["model_id"] == "nvidia/nemotron-3-super-120b-a12b"
    assert nebius.client_args["base_url"] == "https://example.invalid/v1/"
    assert nebius.config["params"]["max_tokens"] == 500


def test_router_with_nebius_first_when_set(monkeypatch):
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key-not-real")
    result = models.build_model(bedrock_region=REGION)
    assert isinstance(result, ModelRouter)
    assert len(result.candidates) == 2
    assert isinstance(result.candidates[0].model, OpenAIModel)
    assert isinstance(result.candidates[1].model, BedrockModel)


def test_groq_is_free_only_by_default(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key-not-real")
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key-not-real")  # present, but paid: not used
    result = models.build_model(bedrock_region=REGION)
    assert isinstance(result, ModelRouter)
    chain = [c.model for c in result.candidates]
    assert [m.config["model_id"] for m in chain] == ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]
    assert all(m.client_args["base_url"] == models.GROQ_BASE_URL for m in chain)
    assert all(m.config["params"] == {"max_tokens": 2000, "temperature": 0.2} for m in chain)
    assert not any(isinstance(m, BedrockModel) for m in chain)


def test_groq_single_model_when_fallback_disabled(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key-not-real")
    monkeypatch.setenv("GROQ_FALLBACK_MODEL_ID", "")
    result = models.build_model(bedrock_region=REGION)
    assert isinstance(result, OpenAIModel) and result.config["model_id"] == "openai/gpt-oss-120b"


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("AXXESS_SUITE_PAID_MODELS", "enabled"),
        ("CALLISMATIC_PAID_FALLBACK", "1"),  # Callismatic's name and values keep working
        ("CALLISMATIC_PAID_FALLBACK", "yes"),
        ("AXXESS_AI_PAID_PROVIDERS", "enabled"),  # AXXESS's name keeps working
    ],
)
def test_paid_fallback_is_opt_in_and_after_groq(monkeypatch, name, value):
    monkeypatch.setenv("GROQ_API_KEY", "test-key-not-real")
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key-not-real")
    monkeypatch.setenv(name, value)
    chain = [c.model for c in models.build_model(bedrock_region=REGION).candidates]
    assert len(chain) == 4
    assert chain[2].client_args["base_url"] == models.NEBIUS_DEFAULT_BASE_URL
    assert isinstance(chain[3], BedrockModel)


def test_paid_stays_off_for_other_values(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key-not-real")
    monkeypatch.setenv("AXXESS_SUITE_PAID_MODELS", "no")
    chain = [c.model for c in models.build_model(bedrock_region=REGION).candidates]
    assert not any(isinstance(m, BedrockModel) for m in chain)


def test_bedrock_only_ignores_groq_and_nebius(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key-not-real")
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key-not-real")
    result = models.build_model(bedrock_region="us-east-1", bedrock_only=True)
    assert isinstance(result, BedrockModel)


def test_bedrock_region_is_explicit_and_env_overrides_it(monkeypatch):
    assert models.get_bedrock_model(region="us-east-1").client.meta.region_name == "us-east-1"
    monkeypatch.setenv("BEDROCK_REGION", "ap-southeast-2")
    assert models.get_bedrock_model(region="us-east-1").client.meta.region_name == "ap-southeast-2"


def test_bedrock_model_id_default_and_aliases(monkeypatch):
    assert models.get_bedrock_model(region=REGION).config["model_id"] == "global.anthropic.claude-sonnet-4-6"
    monkeypatch.setenv("OMNIDAMUS_BEDROCK_MODEL_ID", "omnidamus-model")
    assert models.get_bedrock_model(region=REGION).config["model_id"] == "omnidamus-model"
    monkeypatch.setenv("BEDROCK_MODEL_ID", "suite-model")
    assert models.get_bedrock_model(region=REGION).config["model_id"] == "suite-model"
