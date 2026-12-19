"""The pytest option --recap-same-as: each recap the tests render is compared with the one of a git ref.

A refactoring of the recap shows the same recap as before. With --recap-same-as=<ref>, such as origin/main, each call
to render_recap_html() also renders the same run record, page and grid CDN with recap/html.py of the ref, and a test
whose recaps differ fails, at their first difference. Only what render_recap_html() runs comes from the ref: both
renders take the page, the grid CDN and the rest of python-lib from the working copy, build_options() and
read_grid_cdn() included, which are in recap/html.py but give the page and the grid CDN. So a change of the pages that
the macros build is not compared, nor a change of what the runner adds to them in finish_page() of core/runner.py: the
notices, the banners of the problems, the "Duration" figure, and the fields of the JSON recap that it writes. Only how
each render shows them is compared.

The ref is 2.1.1 or later. With an older one, such as 2.1.0, every test that renders a recap fails: its recap/html.py
reads the tone of a figure, a field that the page has no longer.

A ref from before the run record, such as 2.1.2, takes the recap of the run in place of the run record: see
adapt_render_of_ref(). A ref up to 2.1.3 imports constants of core/options.py by the names they had then: see
RENAMED_CONSTANTS. It also reads a field of the page by its old name: see RENAMED_FIELDS.
"""

import inspect
import subprocess
import sys
from collections.abc import Callable, Generator
from operator import attrgetter
from types import ModuleType
from typing import Optional, TypedDict

import pytest

import core.options
import recap.html
from core.record import RunRecord
from recap.html import GridCdn
from recap.page import RecapPage
from support.dataiku_stub import ROOT

OPTION = "--recap-same-as"
HTML_FILE = "python-lib/recap/html.py"
# The constants of core/options.py renamed since 2.1.3: their old name, which recap/html.py of an older ref imports, and
# their name.
RENAMED_CONSTANTS = {
    "RECAP_ERROR_CHOICES": "SUMMARY_ERROR_CHOICES",
    "RECAP_OPTION_DEFAULTS": "SUMMARY_OPTION_DEFAULTS",
    "RECAP_OPTION_LABELS": "SUMMARY_OPTION_LABELS",
}
# The fields of RecapPage renamed since 2.1.3: their old name, which recap/html.py of an older ref reads, and their
# name.
RENAMED_FIELDS = {"summary": "json_recap"}
# A page that also has the old names.
PageForRef = type(
    "PageForRef", (RecapPage,), {old_name: property(attrgetter(name)) for old_name, name in RENAMED_FIELDS.items()}
)
# The characters of each recap shown on each side of their first difference.
CONTEXT = 60


class ComparedRecaps(TypedDict):
    """The recaps compared with those of the ref, filled in as the tests run."""

    ref: str
    count: int
    differing: int
    differences: list[str]  # Those of the running test, not yet reported.


COMPARED = pytest.StashKey[ComparedRecaps]()


def pytest_addoption(parser: pytest.Parser) -> None:
    """Add --recap-same-as. tests/conftest.py names this plugin, so pytest loads it at startup."""
    parser.addoption(
        OPTION,
        metavar="REF",
        help="Also render each recap with recap/html.py of a git ref, such as origin/main, and fail a test whose "
        "recap differs.",
    )


def load_html_at(ref: str) -> ModuleType:
    """Load recap/html.py of a git ref as a module, which imports the rest of python-lib from the working copy.

    :raises pytest.UsageError: when git cannot read the file at the ref
    """
    shown = subprocess.run(
        ["git", "show", f"{ref}:{HTML_FILE}"], cwd=ROOT, capture_output=True, encoding="utf-8", check=False
    )
    if shown.returncode:
        raise pytest.UsageError(f"{OPTION}: git cannot read {HTML_FILE} at {ref}: {shown.stderr.strip()}")
    module = ModuleType("recap_html_at_ref")
    module.__file__ = f"{ref}:{HTML_FILE}"
    with pytest.MonkeyPatch.context() as patch:
        for old_name, name in RENAMED_CONSTANTS.items():
            patch.setattr(core.options, old_name, getattr(core.options, name), raising=False)
        exec(compile(shown.stdout, module.__file__, "exec"), module.__dict__)
    return module


def adapt_render_of_ref(ref_module: ModuleType) -> Callable[[RunRecord, RecapPage, Optional[GridCdn]], str]:
    """Return render_recap_html() of the ref, given the arguments that it takes.

    Before the run record, its first argument was the recap of the run, a dict, which held the fields of the run
    record and the notices of the run: the function returned gives it one, from the run record and the page.
    """
    render: Callable[..., str] = ref_module.render_recap_html
    if next(iter(inspect.signature(render).parameters)) != "recap":
        return render

    def render_from_recap(record: RunRecord, page: RecapPage, grid_cdn: Optional[GridCdn]) -> str:
        # The keys that render_recap_html() of these refs reads.
        recap_data = {
            "run_id": record.run_id,
            "macro_label": record.macro_label,
            "project_key": record.project_key,
            "run_by": record.run_by,
            "started_at": record.started_at,
            "notices": page.notices,
            "recap_dataset_result": record.summary_dataset,
        }
        return render(recap_data, page, grid_cdn)

    return render_from_recap


def describe_difference(at_ref: str, working_copy: str) -> str:
    """Return where two recaps first differ, with the text around it in each."""
    index = next(
        (i for i, (old, new) in enumerate(zip(at_ref, working_copy)) if old != new),
        min(len(at_ref), len(working_copy)),
    )
    start = max(0, index - CONTEXT)
    return (
        f"they differ at character {index}:\n"
        f"  at the ref:       ...{at_ref[start : index + CONTEXT]}...\n"
        f"  working copy:     ...{working_copy[start : index + CONTEXT]}..."
    )


def pytest_configure(config: pytest.Config) -> None:
    """With the option, make each call to render_recap_html() compare its recap with the one of the ref.

    :raises pytest.UsageError: when git cannot read recap/html.py at the ref, which stops pytest
    """
    ref = config.getoption(OPTION)
    if not ref:
        return
    render_at_ref = adapt_render_of_ref(load_html_at(ref))
    compared = ComparedRecaps(ref=ref, count=0, differing=0, differences=[])
    config.stash[COMPARED] = compared
    render = recap.html.render_recap_html

    def render_and_compare(record: RunRecord, page: RecapPage, grid_cdn: Optional[GridCdn] = None) -> str:
        html = render(record, page, grid_cdn)
        compared["count"] += 1
        try:
            html_of_ref = render_at_ref(record, PageForRef(*page), grid_cdn)
        except Exception as error:
            # The ref cannot render a page of the working copy: that is a difference too.
            difference = f"recap/html.py of the ref fails on it: {type(error).__name__}: {error}"
        else:
            if html_of_ref == html:
                return html
            difference = describe_difference(html_of_ref, html)
        compared["differing"] += 1
        compared["differences"].append(f"A recap of this test differs from the one of {ref}: {difference}")
        return html

    # The modules that imported render_recap_html before this hook, such as core.runner, and recap.html itself.
    for module in list(sys.modules.values()):
        if getattr(module, "render_recap_html", None) is render:
            module.__dict__["render_recap_html"] = render_and_compare


@pytest.hookimpl(wrapper=True)
def pytest_runtest_call(item: pytest.Item) -> Generator[None, None, None]:
    """Fail a test that passed, when one of its recaps differs from the one of the ref."""
    compared = item.config.stash.get(COMPARED, None)
    if compared is None:
        return (yield)
    try:
        result = yield
    finally:
        differences = compared["differences"][:]
        compared["differences"].clear()
    if differences:
        pytest.fail("\n".join(differences), pytrace=False)
    return result


def pytest_terminal_summary(terminalreporter: pytest.TerminalReporter, config: pytest.Config) -> None:
    """Say how many recaps were compared with those of the ref, and how many differ."""
    compared = config.stash.get(COMPARED, None)
    if compared:
        terminalreporter.write_line(
            f"{OPTION}={compared['ref']}: {compared['count']} recaps compared with recap/html.py of the ref, "
            f"{compared['differing']} different."
        )
