"""defaults/models.json is the single source; these values must match Callismatic's today."""

from axxess_suite import defaults


def test_values_match_callismatic_models_py():
    d = defaults.models()
    assert d["groq"] == {
        "base_url": "https://api.groq.com/openai/v1",
        "model_id": "openai/gpt-oss-120b",
        "fallback_model_id": "openai/gpt-oss-20b",
        "max_tokens": 2000,
        "temperature": 0.2,
    }
    assert d["nebius"] == {
        "base_url": "https://api.tokenfactory.nebius.com/v1/",
        "model_id": "nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B",
        "max_tokens": 8000,
    }
    assert d["bedrock"] == {"model_id": "global.anthropic.claude-sonnet-4-6", "temperature": 0.2}


def test_env_first_counts_empty_as_set(monkeypatch):
    monkeypatch.delenv("A_SUITE_TEST", raising=False)
    monkeypatch.setenv("B_SUITE_TEST", "")
    monkeypatch.setenv("C_SUITE_TEST", "c")
    assert defaults.env_first("A_SUITE_TEST", "B_SUITE_TEST", "C_SUITE_TEST") == ""
    assert defaults.env_first("A_SUITE_TEST") is None


def test_the_suite_name_wins_over_aliases(monkeypatch):
    monkeypatch.setenv("AXXESS_SUITE_PAID_MODELS", "no")
    monkeypatch.setenv("CALLISMATIC_PAID_FALLBACK", "1")
    assert defaults.paid_models_enabled() is False
    monkeypatch.delenv("AXXESS_SUITE_PAID_MODELS")
    assert defaults.paid_models_enabled() is True
