"""Tests that a failure shows no secret of the config file of the integration tests: no API key, and no password.

They need no DSS: the config file is made up, and fakes stand in for the DSS client and the login page.
"""

import base64
import json
import sys
import types
from typing import Any

import pytest

from screenshots.dss_ui import DssUiError, UiLogin, log_in

API_KEYS = {role: f"dkuaps-made-up-key-of-the-{role}" for role in ("admin", "editor", "reader")}
PASSWORD = "made-up-password"
# A fixture that fails, and an assert on the config file, which pytest explains with its repr().
FAILING_TESTS = """
def test_the_plugin(admin):
    pass

def test_the_config_file(config):
    assert not config
"""
ADMIN_HEADER = "Basic " + base64.b64encode(f"{API_KEYS['admin']}:".encode()).decode()


class FakeClientOfStoppedDSS:
    """Stands in for dataikuapi.DSSClient, when DSS does not answer."""

    def __init__(self, url: str, api_key: str) -> None:
        self.api_key = api_key

    def list_plugins(self) -> None:
        """Fail in a function that takes the API key in a header, as the HTTP library does."""
        self.send({"Authorization": "Basic " + base64.b64encode(f"{self.api_key}:".encode()).decode()})

    def send(self, headers: dict[str, str]) -> None:
        raise ConnectionError("DSS does not answer")


@pytest.mark.parametrize("option", ["-q", "--tb=long", "--showlocals", "--full-trace", "-vvv", "--debug"])
def test_a_failed_integration_test_shows_its_error_and_no_secret(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, option: str
) -> None:
    config = {"url": "http://dss", "project_owner": "admin", "api_keys": API_KEYS, "ui_password": PASSWORD}
    config_path = pytester.path / "dss-integration.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    monkeypatch.setenv("DSS_INTEGRATION_CONFIG", str(config_path))
    dataikuapi = types.ModuleType("dataikuapi")
    setattr(dataikuapi, "DSSClient", FakeClientOfStoppedDSS)  # noqa: B010
    monkeypatch.setitem(sys.modules, "dataikuapi", dataikuapi)
    pytester.makepyfile(FAILING_TESTS)

    result = pytester.runpytest("-p", "integration.fixtures", option)

    result.assert_outcomes(errors=1, failed=1)
    debug_logs = [path.read_text(encoding="utf-8") for path in pytester.path.glob("pytestdebug.log")]
    output = "\n".join([result.stdout.str(), result.stderr.str(), *debug_logs])
    assert "ConnectionError: DSS does not answer" in output
    assert [secret for secret in (*API_KEYS.values(), PASSWORD, ADMIN_HEADER) if secret in output] == []


def test_the_ui_login_hides_its_password_in_an_assert() -> None:
    assert PASSWORD not in repr(UiLogin("admin", PASSWORD))


class FakeLoginPage:
    """Stands in for a page of Playwright whose password field cannot be filled."""

    def __init__(self, error: type[Exception]) -> None:
        self.error = error

    def goto(self, path: str) -> None:
        """Open the page."""

    def get_by_role(self, role: str, name: str) -> "FakeLoginPage":
        """Return the field: the page stands in for it too."""
        return self

    def fill(self, text: str) -> None:
        """Fail as Playwright does, with the text it types in its message, for the password only."""
        if text == PASSWORD:
            raise self.error(f'Timeout 30000ms exceeded. Call log: fill("{text}")')


def test_a_login_form_that_cannot_be_filled_shows_no_password(monkeypatch: pytest.MonkeyPatch) -> None:
    class PlaywrightError(Exception):
        """Stands in for playwright.sync_api.Error."""

    class PlaywrightTimeoutError(PlaywrightError):
        """Stands in for playwright.sync_api.TimeoutError."""

    sync_api: Any = types.ModuleType("playwright.sync_api")
    sync_api.Error, sync_api.TimeoutError = PlaywrightError, PlaywrightTimeoutError
    monkeypatch.setitem(sys.modules, "playwright", types.ModuleType("playwright"))
    monkeypatch.setitem(sys.modules, "playwright.sync_api", sync_api)

    with pytest.raises(DssUiError) as raised:
        log_in(FakeLoginPage(PlaywrightTimeoutError), "admin", PASSWORD)

    assert "could not be filled: PlaywrightTimeoutError" in str(raised.value)
    assert PASSWORD not in str(raised.value)
    assert raised.value.__suppress_context__
