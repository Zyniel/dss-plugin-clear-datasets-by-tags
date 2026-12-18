"""The setup of pytest for all the tests: the fixtures of a real DSS, and the options --screenshots and --recap-same-as.

pytest takes pytest plugins and command-line options only from the conftest.py files it loads at startup, and from
the plugins they name. This one, at the root of the tests, is always among them, so all are here or named here.
"""

import pytest

# The fixtures of the integration tests, for every test folder, the option --recap-same-as, and pytester, which runs
# pytest in a test.
pytest_plugins = ["integration.fixtures", "support.recap_same_as", "pytester"]


def pytest_addoption(parser: pytest.Parser) -> None:
    """Add --screenshots: without it, tests/screenshots/conftest.py skips the screenshot tests."""
    parser.addoption(
        "--screenshots",
        action="store_true",
        help="Run the screenshot tests of tests/screenshots, on the DSS of DSS_INTEGRATION_CONFIG.",
    )
