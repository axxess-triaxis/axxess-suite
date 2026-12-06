import json

import pytest

from axxess_suite import registry as reg
from axxess_suite import secrets as sec
from axxess_suite import stage as st

PROD_BUS = "arn:aws:events:ap-southeast-2:227214487086:event-bus/still"


# --- registry -----------------------------------------------------------------------------


def test_registry_never_lists_vercel_hosts():
    data = reg.registry()
    for host in data["production_hosts"] + data["staging_hosts"]:
        assert not host.endswith(".vercel.app"), host


def test_production_and_staging_hosts_do_not_overlap():
    data = reg.registry()
    assert not set(data["production_hosts"]) & set(data["staging_hosts"])


@pytest.mark.parametrize(
    "value",
    [
        PROD_BUS,
        "arn:aws:events:us-east-1:111111111111:event-bus/still",
        "https://landing.triaxisventures.com/api/agents/mcp",
        "https://INVESTOR.triaxisventures.com:443/api/stack/results",
        "lite.triaxisventures.com",
        "suite.triaxisventures.com/callismatic",
    ],
)
def test_production_identifiers(value):
    assert reg.is_production_identifier(value)


@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        "arn:aws:events:ap-southeast-2:227214487086:event-bus/still-staging",
        "https://axxess-landing-staging.onrender.com/api/agents/mcp",
        "https://landing.triaxisventures.com.evil.example/x",
        "https://example.com/?next=https://landing.triaxisventures.com",
    ],
)
def test_not_production_identifiers(value):
    assert not reg.is_production_identifier(value)


def test_require_not_production_names_the_bad_values():
    with pytest.raises(reg.ProductionIdentifierError, match="STILL_EVENT_BUS_ARN"):
        reg.require_not_production(
            "staging",
            STILL_EVENT_BUS_ARN=PROD_BUS,
            AXXESS_MCP_URL="https://axxess-landing-staging.onrender.com/api/agents/mcp",
        )
    reg.require_not_production("production", STILL_EVENT_BUS_ARN=PROD_BUS)


# --- stage --------------------------------------------------------------------------------


@pytest.fixture
def clean_env(monkeypatch):
    monkeypatch.delenv("AXXESS_SUITE_STAGE", raising=False)
    monkeypatch.delenv("AXXESS_SUITE_SIDE_EFFECTS", raising=False)
    return monkeypatch


def test_unset_stage_is_development(clean_env):
    assert st.current_stage() == "development"
    assert not st.side_effects_allowed()


@pytest.mark.parametrize(("raw", "stage"), [("prod", "production"), (" Staging ", "staging"), ("preview", "staging")])
def test_stage_aliases(clean_env, raw, stage):
    clean_env.setenv("AXXESS_SUITE_STAGE", raw)
    assert st.current_stage() == stage


def test_unknown_stage_is_an_error(clean_env):
    clean_env.setenv("AXXESS_SUITE_STAGE", "qa")
    with pytest.raises(st.StageError):
        st.current_stage()


def test_require_staging_refuses_production(clean_env):
    clean_env.setenv("AXXESS_SUITE_STAGE", "production")
    with pytest.raises(st.StageError):
        st.require_staging()
    assert st.side_effects_allowed()


def test_side_effects_need_explicit_override_outside_production(clean_env):
    clean_env.setenv("AXXESS_SUITE_STAGE", "staging")
    assert not st.side_effects_allowed()
    clean_env.setenv("AXXESS_SUITE_SIDE_EFFECTS", "enabled")
    assert st.side_effects_allowed()


def test_guard_uses_current_stage(clean_env):
    clean_env.setenv("AXXESS_SUITE_STAGE", "staging")
    with pytest.raises(reg.ProductionIdentifierError):
        st.guard(STILL_EVENT_BUS_ARN=PROD_BUS)
    clean_env.setenv("AXXESS_SUITE_STAGE", "production")
    assert st.guard(STILL_EVENT_BUS_ARN=PROD_BUS) == "production"


# --- secrets ------------------------------------------------------------------------------


class FakeSecrets:
    def __init__(self, value):
        self.value = value
        self.calls = []

    def get_secret_value(self, SecretId):  # noqa: N803 -- boto3's parameter name
        self.calls.append(SecretId)
        return {"SecretString": self.value}


def test_no_arn_is_a_local_run():
    fake = FakeSecrets("{}")
    assert sec.load_json_secret_into_env("", client=fake) == []
    assert sec.load_json_secret_into_env(None, client=fake) == []
    assert fake.calls == []


def test_json_secret_goes_into_env_and_files(monkeypatch, tmp_path):
    monkeypatch.delenv("SUITE_TEST_A", raising=False)
    monkeypatch.setenv("SUITE_TEST_B", "kept")
    monkeypatch.delenv("SUITE_TEST_FILE", raising=False)
    fake = FakeSecrets(json.dumps({"SUITE_TEST_A": "a", "SUITE_TEST_B": "b", "SA_JSON": '{"k": 1}'}))
    path = tmp_path / "sa" / "service-account.json"

    names = sec.load_json_secret_into_env(
        " arn:secret ",
        file_keys={"SA_JSON": ("SUITE_TEST_FILE", str(path))},
        overwrite=False,
        client=fake,
    )

    assert fake.calls == ["arn:secret"]
    assert names == ["SUITE_TEST_A", "SUITE_TEST_FILE"]
    assert path.read_text(encoding="utf-8") == '{"k": 1}'
    import os

    assert os.environ["SUITE_TEST_A"] == "a"
    assert os.environ["SUITE_TEST_B"] == "kept"
    assert os.environ["SUITE_TEST_FILE"] == str(path)
    assert "SA_JSON" not in os.environ


def test_secret_must_be_a_json_object():
    with pytest.raises(ValueError):
        sec.load_json_secret_into_env("arn", client=FakeSecrets("[1, 2]"))


def test_load_secret_needs_an_arn():
    with pytest.raises(ValueError):
        sec.load_secret(" ", client=FakeSecrets("x"))
