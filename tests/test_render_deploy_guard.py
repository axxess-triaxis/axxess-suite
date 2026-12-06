import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "scripts" / "render_deploy_guard.py"
spec = importlib.util.spec_from_file_location("render_deploy_guard", SCRIPT)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)

HOOK = "https://api.render.com/deploy/srv-abc?key=xyz"


def test_staging_to_staging_host_is_fine():
    assert guard.check("staging", "https://axxess-landing-staging.onrender.com", HOOK) == []


def test_staging_to_production_host_is_refused():
    problems = guard.check("staging", "https://landing.triaxisventures.com/", HOOK)
    assert problems and "production host" in problems[0]


def test_production_must_target_a_registered_production_host():
    assert guard.check("prod", "https://landing.triaxisventures.com", HOOK) == []
    problems = guard.check("production", "https://axxess-landing-staging.onrender.com", HOOK)
    assert problems and "not a production host" in problems[0]


@pytest.mark.parametrize(
    "hook",
    ["http://api.render.com/deploy/srv-abc", "https://evil.example/deploy/srv-abc", "https://api.render.com/v1/services"],
)
def test_hook_must_be_a_render_deploy_hook(hook):
    problems = guard.check("staging", "https://axxess-lite-staging.onrender.com", hook)
    assert problems == ["the deploy hook is not a Render deploy hook URL (value not shown)"]


def test_url_must_be_https_and_stage_known():
    assert guard.check("staging", "http://axxess-lite-staging.onrender.com") == ["service-url must be an https URL"]
    assert guard.check("qa", "https://x.onrender.com") == ["unknown stage 'qa'"]


def test_main_never_prints_the_hook(monkeypatch, capsys):
    monkeypatch.setenv("HOOK", "https://evil.example/deploy/secret-value")
    assert guard.main(["--stage", "staging", "--url", "https://x-staging.onrender.com", "--hook-env", "HOOK"]) == 1
    assert "secret-value" not in capsys.readouterr().out
