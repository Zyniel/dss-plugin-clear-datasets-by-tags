"""Tests of the plugin files, run on every macro: a new macro gets them without writing a test.

For each folder of python-runnables, they check its runnable.json and its runnable.py against the
macro of the same id, in its macro package, and that the bug report form, the README and the admin
guide name it. They also check plugin.json and the plugin zip.
"""

import re
import shutil
import subprocess
import sys
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from build_plugin_zip import PLUGIN_FOLDERS, build_plugin_zip
from core.macro import MaintenanceMacro
from core.options import (
    RUN_ERROR_CHOICES,
    RUN_OPTION_DEFAULTS,
    RUN_OPTION_LABELS,
    SUMMARY_ERROR_CHOICES,
    SUMMARY_OPTION_DEFAULTS,
    SUMMARY_OPTION_LABELS,
)
from recap.html import AG_GRID_DEFAULT_INTEGRITY, AG_GRID_DEFAULT_URL
from release import FORM_INTRO_FILE
from support.dataiku_stub import ROOT, install_fake_dataiku, load_module, load_runnable_class
from support.fakes import PROJECT_KEY, FakeClient, FakeProject
from support.files import read_json
from support.forms import (
    CODE_SPAN,
    FOLD,
    FORM_INTRO_FOLDERS,
    FORM_INTRO_KEY,
    GUIDE_LINK,
    MACRO_FOLDERS,
    FormIntroParts,
    find_form_intro_parts,
    first_sentence,
    named_params,
    read_form,
    read_form_intro,
    read_label,
    read_tile_text,
)
from support.packages import MACRO_PACKAGES, find_package, list_macros

PLUGIN_ID = "clear-datasets-by-tags"
# The heading of the macros of the plugin on the Macros page of a project.
CATEGORY = "Project maintenance"
# The options of the "Run" section, only in the forms of the macros that change data.
RUN_PARAMS = ["on_error"]
# The options every form ends with, in its "Summary" section.
SUMMARY_PARAMS = ["recap_to_dataset", "recap_dataset", "recap_append", "on_recap_error"]
# The options shown only when "Write to a dataset" is checked.
SUMMARY_DATASET_PARAMS = ["recap_dataset", "recap_append", "on_recap_error"]
# The visibility conditions of the forms: "model.<checkbox>", or "model.<select list> != '<one of its choices>'".
VISIBILITY_CONDITION = re.compile(r"model\.(\w+)(?: != '(\w+)')?")
# The select lists of what to do on errors, with their choices.
ERROR_CHOICE_PARAMS = {"on_error": RUN_ERROR_CHOICES, "on_recap_error": SUMMARY_ERROR_CHOICES}
# The form of a bug report on GitHub, whose "Macro" list names each macro.
BUG_REPORT_FORM = ROOT / ".github" / "ISSUE_TEMPLATE" / "bug_report.yml"
# The README, with a section for each macro in "The macros".
README = ROOT / "README.md"
# The admin guide, whose rights table names each macro.
ADMIN_GUIDE = ROOT / "docs" / "admin-guide.md"
# The longest tile text that the tile of a macro shows whole: 3 lines of the Macros page of DSS, which cuts a
# 4th line under a fade. See docs/dev/verification.md.
TILE_TEXT_MAX_LENGTH = 130
# The HTML tags a form intro may use: some of those that the sanitizer of DSS keeps. It removes the others and keeps
# their text: a fold would show unfolded, and `<category>` would vanish. Add one only once docs/dev/verification.md says
# that DSS keeps it.
FORM_INTRO_HTML_TAGS = {"details", "summary", "ul", "li", "p", "b", "strong", "code", "a", "br"}
HTML_TAG = re.compile(r"</?([A-Za-z][A-Za-z0-9]*)")
LINK = re.compile(r'href="([^"]*)"')
# The start of a fold of a form intro, whatever its attributes.
FOLD_START = re.compile(r"<details\b")
# The files whose texts DSS shows the user: plugin.json, and the form of each macro.
SHOWN_TEXT_FILES = ["plugin.json", *(f"python-runnables/{folder}/runnable.json" for folder in MACRO_FOLDERS)]
# A text between single quotes, such as 'Fail the run'. An apostrophe inside a word, as in "don't", is not one.
SINGLE_QUOTED = re.compile(r"(?<!\w)'[^']*'(?!\w)")


def macro_of(folder: str) -> MaintenanceMacro:
    """Return the macro of a folder of python-runnables: the macro of the same id, in its macro package."""
    return next(macro for macro in list_macros(find_package(folder)) if macro.id == folder)


# plugin.json


def test_plugin_id_and_versions() -> None:
    plugin = read_json(ROOT / "plugin.json")
    project_text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    readme = README.read_text(encoding="utf-8")

    assert plugin["id"] == PLUGIN_ID
    assert f'\nversion = "{plugin["version"]}"\n' in project_text
    # The README is written by hand, and also goes into the zip. It names the plugin id, and holds no version:
    # a release never changes it (see release.py).
    assert f"the id `{plugin['id']}`" in readme
    assert plugin["version"] not in readme


def test_the_documentation_link_is_the_readme_at_the_version_of_the_plugin() -> None:
    # "Plugin documentation", on the page of the plugin in DSS, opens it. release.py writes the version of each release.
    plugin = read_json(ROOT / "plugin.json")

    readme_url = f"https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/{plugin['version']}/README.md"
    assert plugin["meta"]["url"] == readme_url


def test_the_plugin_settings_default_to_the_ag_grid_of_the_code() -> None:
    settings = named_params(read_json(ROOT / "plugin.json"))

    assert settings["ag_grid_url"]["defaultValue"] == AG_GRID_DEFAULT_URL
    assert settings["ag_grid_integrity"]["defaultValue"] == AG_GRID_DEFAULT_INTEGRITY


def test_the_plugin_settings_have_nothing_for_the_tags_of_the_forms() -> None:
    # The "Cat. Tags" lists and their setting "Tag categories" are gone: an administrator has nothing to manage. See
    # docs/adr/0005-category-tags-are-typed-not-picked-from-a-list.md.
    plugin = read_json(ROOT / "plugin.json")

    assert "listed_tag_categories" not in named_params(plugin)
    assert "Tag lists" not in separators_of(plugin)


# Each macro


def test_each_macro_folder_has_its_macro_and_back() -> None:
    assert MACRO_FOLDERS
    assert sorted(macro.id for package in MACRO_PACKAGES for macro in list_macros(package)) == MACRO_FOLDERS


@pytest.mark.parametrize("package", MACRO_PACKAGES)
def test_a_macro_package_holds_the_macro_of_its_name_and_its_variants(package: str) -> None:
    # A variant does the same work from another form: its id is the id of its macro, a dash, then what differs. See
    # docs/adr/0007-a-macro-package-holds-a-macro-and-its-variants.md.
    macro_id = package.replace("_", "-")
    ids = [macro.id for macro in list_macros(package)]

    assert macro_id in ids
    assert all(id_ == macro_id or id_.startswith(f"{macro_id}-") for id_ in ids), ids


@pytest.mark.parametrize("folder", MACRO_FOLDERS)
def test_the_form_describes_its_macro(folder: str) -> None:
    form = read_form(folder)
    macro = macro_of(folder)

    assert macro.id == folder
    assert form["meta"]["label"] == macro.label
    assert form["meta"]["category"] == CATEGORY
    assert form["meta"]["description"]
    assert form["meta"]["icon"]
    assert form["impersonate"] is True  # The macro acts with the rights of the user who runs it.
    assert form["permissions"]
    assert form["resultType"] == "HTML"
    assert form["macroRoles"] == [{"type": "PROJECT_MACROS"}]
    # Its script would be in resource/, which the plugin zip no longer holds: the "Cat. Tags" lists that used one are
    # gone. See docs/adr/0005-category-tags-are-typed-not-picked-from-a-list.md.
    assert "paramsPythonSetup" not in form


def test_the_ranks_of_the_macros_follow_the_order_of_their_tiles() -> None:
    # The page of the plugin in DSS lists the macros by rank, and the Macros page of a project by label. See
    # docs/dev/verification.md.
    ranks = {read_label(folder): read_form(folder)["meta"].get("displayOrderRank") for folder in MACRO_FOLDERS}
    labels = sorted(ranks, key=str.lower)

    expected = {label: rank for rank, label in enumerate(labels, start=1)}
    assert ranks == expected, 'Set "displayOrderRank" in each runnable.json, as docs/dev/adding-a-macro.md says.'


@pytest.mark.parametrize("folder", MACRO_FOLDERS)
def test_the_tile_text_fits_the_three_lines_of_the_tile(folder: str) -> None:
    tile_text = read_tile_text(folder)

    assert len(tile_text) <= TILE_TEXT_MAX_LENGTH, f"{len(tile_text)} characters: {tile_text}"


@pytest.mark.parametrize("folder", MACRO_FOLDERS)
def test_the_form_intro_is_never_in_runnable_json_which_dss_reads_first(folder: str) -> None:
    # A form intro is in long-description.md, next to runnable.json: in one place.
    assert FORM_INTRO_KEY not in read_form(folder)


@pytest.mark.parametrize("folder", MACRO_FOLDERS)
def test_the_form_intro_starts_with_the_first_sentence_of_the_tile_text(folder: str) -> None:
    # The form says it is the macro whose tile was clicked.
    assert read_form_intro(folder).startswith(first_sentence(read_tile_text(folder)))


@pytest.mark.parametrize("folder", MACRO_FOLDERS)
def test_the_form_intro_uses_only_the_html_tags_that_dss_keeps(folder: str) -> None:
    # The fold of a form intro is HTML: DSS would remove it silently, and show its text unfolded.
    tags = set(HTML_TAG.findall(CODE_SPAN.sub("", read_form_intro(folder))))

    assert tags - FORM_INTRO_HTML_TAGS == set()


@pytest.mark.parametrize("folder", MACRO_FOLDERS)
def test_each_fold_of_the_form_intro_starts_with_its_title_on_one_line(folder: str) -> None:
    # The refresh finds the fold with FOLD, and checks it on DSS only when it finds it: a fold written otherwise goes
    # unchecked.
    intro = CODE_SPAN.sub("", read_form_intro(folder))

    assert len(FOLD.findall(intro)) == len(FOLD_START.findall(intro))


def test_the_fold_titles_the_code_spans_and_the_guide_link_of_a_form_intro_are_found() -> None:
    # They are what the screenshot refresh checks on DSS.
    url = "https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.2/docs/macros/new-macro/user-guide.md"
    intro = (
        "Does the work. Write a tag `<category>:<value>`.\n\n"
        "<details><summary>How it works</summary><ul>\n<li>Quote `a,b`.</li>\n</ul>\n"
        f'<p><a href="{url}">Read the user guide</a></p>\n</details>\n'
    )

    assert find_form_intro_parts(intro) == FormIntroParts(
        fold_titles=["How it works"], codes=["<category>:<value>", "a,b"], guide_urls=[url]
    )


@pytest.mark.parametrize("folder", FORM_INTRO_FOLDERS)
def test_the_form_intro_links_a_guide_of_the_repository_at_the_version_of_the_plugin(folder: str) -> None:
    # An installed version links the guide of that version. release.py writes the version of each release.
    intro = read_form_intro(folder)
    links = list(GUIDE_LINK.finditer(intro))

    assert len(links) == 1
    assert LINK.findall(intro) == [links[0]["url"]]  # No other link, such as one to main.
    assert links[0]["version"] == read_json(ROOT / "plugin.json")["version"]
    assert (ROOT / links[0]["guide"]).is_file(), links[0]["guide"]


def separators_of(form: dict[str, Any]) -> list[str]:
    """Return the titles of the sections of a form, in their order."""
    return [param["label"] for param in form["params"] if param["type"] == "SEPARATOR"]


def check_defaults_and_labels(
    params: dict[str, dict[str, Any]], defaults: dict[str, Any], labels: dict[str, str]
) -> None:
    """Check that the parameters of a form have the default values and the labels of the code."""
    for option, default in defaults.items():
        value = params[option]["defaultValue"]
        assert (value, type(value)) == (default, type(default)), option
    for option, label in labels.items():
        assert params[option]["label"] == label, option


@pytest.mark.parametrize("folder", MACRO_FOLDERS)
def test_the_form_ends_with_the_summary_options(folder: str) -> None:
    form = read_form(folder)
    params = named_params(form)

    assert list(params)[-len(SUMMARY_PARAMS) :] == SUMMARY_PARAMS
    assert separators_of(form)[-1] == "Summary"
    check_defaults_and_labels(params, SUMMARY_OPTION_DEFAULTS, SUMMARY_OPTION_LABELS)
    assert params["recap_dataset"]["type"] == "DATASET"
    for name in SUMMARY_DATASET_PARAMS:
        assert params[name]["visibilityCondition"] == "model.recap_to_dataset", name


@pytest.mark.parametrize("folder", MACRO_FOLDERS)
def test_the_error_choices_are_select_lists_with_the_choices_of_the_code(folder: str) -> None:
    params = named_params(read_form(folder))

    for name, choices in ERROR_CHOICE_PARAMS.items():
        if name in params:
            assert (params[name]["type"], params[name]["mandatory"]) == ("SELECT", True), name
            expected = [{"value": value, "label": label} for value, label in choices.items()]
            assert params[name]["selectChoices"] == expected, name


@pytest.mark.parametrize("folder", MACRO_FOLDERS)
def test_only_a_macro_that_changes_data_has_the_run_options(folder: str) -> None:
    form = read_form(folder)
    params = named_params(form)
    changes_data = "simulate" in params

    assert ("on_error" in params) is changes_data
    assert ("Run" in separators_of(form)) is changes_data
    if changes_data:
        assert list(params)[-len(RUN_PARAMS + SUMMARY_PARAMS) :] == RUN_PARAMS + SUMMARY_PARAMS
        assert separators_of(form)[-2:] == ["Run", "Summary"]
        check_defaults_and_labels(params, RUN_OPTION_DEFAULTS, RUN_OPTION_LABELS)


@pytest.mark.parametrize("folder", MACRO_FOLDERS)
def test_the_form_parameters_are_well_formed(folder: str) -> None:
    form = read_form(folder)
    params = named_params(form)

    assert len(params) == len([param for param in form["params"] if "name" in param])
    for param in form["params"]:
        if param["type"] == "STRINGS":
            # Each field of tags gets its own empty default: a DSS form once sent the value of one in another.
            assert param.get("defaultValue") == [], param["name"]
        condition = param.get("visibilityCondition")
        if condition:
            match = VISIBILITY_CONDITION.fullmatch(condition)
            assert match, condition
            assert match.group(1) in params, condition
            if match.group(2):
                choices = [choice["value"] for choice in params[match.group(1)]["selectChoices"]]
                assert match.group(2) in choices, condition


def texts_of(settings: dict[str, Any]) -> list[str]:
    """Return what a form or plugin.json shows the user: its name, the labels, the descriptions and the choices."""
    texts = [settings["meta"]["label"], settings["meta"]["description"]]
    for param in settings["params"]:
        texts += [param.get("label", ""), param.get("description", "")]
        texts += [choice["label"] for choice in param.get("selectChoices", [])]
    return texts


@pytest.mark.parametrize("path", SHOWN_TEXT_FILES)
def test_the_texts_say_clear_not_purge(path: str) -> None:
    # The word of the glossary. Parameter names such as purge_shared are API names: they stay.
    texts = texts_of(read_json(ROOT / path))

    assert [text for text in texts if "purge" in text.lower()] == []


@pytest.mark.parametrize("path", SHOWN_TEXT_FILES)
def test_the_texts_quote_a_label_or_a_choice_between_double_quotes(path: str) -> None:
    # As the messages of the code do: see "Messages" in CODING_STANDARDS.md.
    texts = texts_of(read_json(ROOT / path))

    assert [quote for text in texts for quote in SINGLE_QUOTED.findall(text)] == []


@pytest.mark.parametrize("folder", MACRO_FOLDERS)
def test_the_runnable_loads_in_dss_and_runs_the_macro_of_its_folder(
    folder: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    install_fake_dataiku(monkeypatch, FakeClient(FakeProject([])))
    runnable_class = load_runnable_class(folder)
    macros_run: list[MaintenanceMacro] = []

    def record_macro(macro: MaintenanceMacro, *args: Any, **kwargs: Any) -> str:
        macros_run.append(macro)
        return ""

    # The runner of core/runner.py, as runnable.py imported it.
    monkeypatch.setitem(runnable_class.run.__globals__, "run_macro", record_macro)
    runnable = runnable_class(PROJECT_KEY, {}, {})
    runnable.run(lambda percent: None)

    assert runnable.get_progress_target() == (100, "NONE")
    assert macros_run == [macro_of(folder)]


# The copies of the names of the macros: a GitHub form and the docs cannot read the runnable.json files.


def lines_between(path: Path, start: str, end: str) -> list[str]:
    """Return the stripped lines of a file from the first start to the end that follows it."""
    text = path.read_text(encoding="utf-8").split(start, 1)[1].split(end, 1)[0]
    return [line.strip() for line in text.splitlines()]


def check_doc_names_macro(
    folder: str,
    doc: Path,
    between: tuple[str, str],
    names_macro: Callable[[str, str], bool],
    addition: str,
) -> None:
    """Check that a line of a doc, between two texts, names the macro of a folder, or say what to add, and where.

    :param names_macro: tells whether a line, stripped, names the macro of a label: names_macro(line, label)
    :param addition: what to add, and where, with "{label}" for the label of the macro
    """
    label = read_label(folder)
    lines = lines_between(doc, *between)
    message = f"Add {addition.format(label=label)}, as docs/dev/adding-a-macro.md says."

    assert any(names_macro(line, label) for line in lines), message


@pytest.mark.parametrize("folder", MACRO_FOLDERS)
def test_the_bug_report_form_lists_the_macro(folder: str) -> None:
    check_doc_names_macro(
        folder,
        BUG_REPORT_FORM,
        # The "Macro" list: from its id to the next field of the form.
        between=("id: macro", "- type:"),
        names_macro=lambda line, label: line == f"- {label}",
        addition='"{label}" to the "Macro" list of the bug report form',
    )


@pytest.mark.parametrize("folder", MACRO_FOLDERS)
def test_the_readme_has_a_section_for_the_macro(folder: str) -> None:
    check_doc_names_macro(
        folder,
        README,
        between=("\n## The macros", "\n## "),
        names_macro=lambda line, label: line == f"### {label}",
        addition='a section "### {label}" to "The macros" of the README',
    )


@pytest.mark.parametrize("folder", MACRO_FOLDERS)
def test_the_admin_guide_gives_the_rights_of_the_macro(folder: str) -> None:
    def in_first_cell(line: str, label: str) -> bool:
        # The first cell of a row of the table: the macros the row is for. The name of a macro followed by " (" is
        # the name of its variant.
        return line.startswith("|") and re.search(rf"{re.escape(label)}(?! \()", line.split("|")[1]) is not None

    check_doc_names_macro(
        folder,
        ADMIN_GUIDE,
        between=("\n## Rights", "\n## "),
        names_macro=in_first_cell,
        addition='"{label}" to the rights table of the admin guide',
    )


# The plugin zip


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    """Return a copy of the script and of the files at the root: the zip in dist/ stays as it is."""
    copy = tmp_path / "repository"
    copy.mkdir()
    for name in ("build_plugin_zip.py", "plugin.json", "README.md", "LICENSE"):
        shutil.copy(ROOT / name, copy)
    return copy


def run_build_script(repository: Path) -> Path:
    """Build the plugin zip of a copy of the repository, from another folder, and return the path of the zip."""
    version = read_json(repository / "plugin.json")["version"]
    subprocess.run([sys.executable, str(repository / "build_plugin_zip.py")], cwd=repository.parent, check=True)
    return repository / "dist" / f"dss-plugin-{PLUGIN_ID}-{version}.zip"


def read_zipped_readme(zip_path: Path) -> str:
    """Return the text of the README that a plugin zip holds."""
    with zipfile.ZipFile(zip_path) as plugin_zip:
        return plugin_zip.read("README.md").decode("utf-8")


def test_plugin_zip_builds_next_to_its_script_from_any_folder(repository: Path) -> None:
    zip_path = run_build_script(repository)

    assert not (repository.parent / "dist").exists()
    with zipfile.ZipFile(zip_path) as plugin_zip:
        assert "plugin.json" in plugin_zip.namelist()


def test_the_readme_of_the_zip_links_the_files_of_its_version_on_github(repository: Path) -> None:
    plugin_text = (repository / "plugin.json").read_text(encoding="utf-8")
    version = read_json(repository / "plugin.json")["version"]
    (repository / "plugin.json").write_text(plugin_text.replace(f'"{version}"', '"9.8.7"'), encoding="utf-8")
    readme = """# Título

[Guide](docs/guide.md#first-run), [below](#below), [site](https://example.com/a.md), [mail](mailto:a@example.com).

![A recap: 2 tags](docs/images/recap.png)

[![License](docs/images/badge.svg)](LICENSE)

<img src="docs/images/form.png" width="600" alt="The form">
<img width="600" src="https://example.com/form.png">
"""
    (repository / "README.md").write_text(readme, encoding="utf-8")

    zipped_readme = read_zipped_readme(run_build_script(repository))

    # A page opens in GitHub, and an image is the image itself, not the page of GitHub around it.
    pages = "https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/9.8.7"
    images = "https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/raw/9.8.7"
    assert zipped_readme.splitlines() == [
        "# Título",
        "",
        f"[Guide]({pages}/docs/guide.md#first-run), [below](#below), [site](https://example.com/a.md), "
        "[mail](mailto:a@example.com).",
        "",
        f"![A recap: 2 tags]({images}/docs/images/recap.png)",
        "",
        f"[![License]({images}/docs/images/badge.svg)]({pages}/LICENSE)",
        "",
        f'<img src="{images}/docs/images/form.png" width="600" alt="The form">',
        '<img width="600" src="https://example.com/form.png">',
    ]
    assert (repository / "README.md").read_text(encoding="utf-8") == readme


def test_the_readme_of_the_zip_has_no_relative_link_or_image_left(repository: Path) -> None:
    zipped_readme = read_zipped_readme(run_build_script(repository))

    targets = re.findall(r"""\]\(([^)]*)\)|(?:src|href)=["']([^"']*)""", zipped_readme)
    assert targets
    assert [target for target in map("".join, targets) if not target.startswith(("https://", "#"))] == []


def test_uv_build_stops_and_gives_the_command_that_builds_the_zip() -> None:
    # pyproject.toml makes build_plugin_zip.py the build backend, so that uv build makes no wheel.
    assert 'build-backend = "build_plugin_zip"' in (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    backend = load_module(ROOT / "build_plugin_zip.py")

    for hook in (backend.build_sdist, backend.build_wheel):
        with pytest.raises(SystemExit, match=r"Build the plugin zip with: uv run python build_plugin_zip\.py$"):
            hook(str(ROOT / "dist"))


def build_and_list_plugin_zip(folder: Path) -> list[str]:
    """Build the plugin zip of the repository in a folder of the test, and return the names of its files."""
    with zipfile.ZipFile(build_plugin_zip(folder)) as plugin_zip:
        return plugin_zip.namelist()


def test_plugin_zip_holds_the_plugin_and_nothing_else(tmp_path: Path) -> None:
    names = build_and_list_plugin_zip(tmp_path)

    assert "plugin.json" in names
    assert "LICENSE" in names
    for folder in MACRO_FOLDERS:
        assert f"python-runnables/{folder}/runnable.json" in names
        assert f"python-runnables/{folder}/runnable.py" in names
        assert f"python-lib/macros/{find_package(folder)}/__init__.py" in names
    for folder in FORM_INTRO_FOLDERS:
        assert f"python-runnables/{folder}/{FORM_INTRO_FILE}" in names
    assert "python-lib/core/runner.py" in names
    assert {name.split("/")[0] for name in names} == {
        "plugin.json",
        "README.md",
        "LICENSE",
        "python-lib",
        "python-runnables",
    }
    assert not [name for name in names if "__pycache__" in name]


def test_the_plugin_folders_are_the_folders_of_the_plugin_zip(tmp_path: Path) -> None:
    # release.py checks that a pull request that changes them adds to the notes of the next release: a folder that
    # the plugin zip holds and the list misses would escape the check.
    folders = {name.split("/")[0] for name in build_and_list_plugin_zip(tmp_path) if "/" in name}

    assert sorted(folders) == sorted(PLUGIN_FOLDERS)
