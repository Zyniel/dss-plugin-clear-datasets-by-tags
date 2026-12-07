"""The refresh of the README screenshots, on the demo projects of the test DSS: see docs/screenshots.md."""

from typing import Any, Callable

from integration.dss import run_macro
from screenshots import dss_ui
from screenshots.demo_projects import SALES, DemoProjects, ReadmeMacro, describe_differences, list_readme_macros
from screenshots.images import build_readme_image, find_page_edges, write_readme_images
from support.forms import CODE_SPAN, FOLD, FORM_INTRO_FOLDERS, GUIDE_LINK, MACRO_FOLDERS, read_form, read_form_intro
from support.pages import read_summary


def describe_api_differences(demo_projects: DemoProjects, macros: list[ReadmeMacro]) -> list[str]:
    """Run each macro on SALES through the API, and describe the results that differ from what the README states."""
    differences = []
    for macro in macros:
        recap = run_macro(demo_projects.sales, macro.runnable_id, macro.form)
        differences += describe_differences(macro.label, macro.expected, macro.read_results(recap))
    return differences


def check_tiles(page: Any) -> None:
    """Check that the tile of each macro of the plugin, on the Macros page of SALES, shows its whole text."""
    dss_ui.open_macros_page(page, SALES)
    for folder in MACRO_FOLDERS:
        meta = read_form(folder)["meta"]
        dss_ui.check_tile(page, meta["label"], meta["description"])


def check_form_intro(dialog: Any, macro: ReadmeMacro) -> None:
    """Check that the dialog of a macro shows its form intro as its long-description.md writes it."""
    intro = read_form_intro(macro.macro_id)
    fold, guide_link = FOLD.search(intro), GUIDE_LINK.search(intro)
    assert fold, f"The form intro of the {macro.label} macro has no fold."
    assert guide_link, f"The form intro of the {macro.label} macro has no guide link."
    dss_ui.check_form_intro(dialog, macro.label, fold["title"], CODE_SPAN.findall(intro), guide_link["url"])


# open_dss_page comes first: a config file with no UI login stops the test before any change on the DSS.
def test_a_refresh_takes_the_readme_screenshots_on_the_demo_projects(
    open_dss_page: Callable[[], Any], ui_login: dss_ui.UiLogin, demo_projects: DemoProjects
) -> None:
    macros = list_readme_macros()
    differences = describe_api_differences(demo_projects, macros)
    # Before any browser step: when a result differs from the README, no image changes.
    assert not differences, "The recaps differ from what the README states:\n" + "\n".join(differences)

    page = open_dss_page()
    # Before any screenshot: what only a real DSS shows of the tiles and of the form intros.
    check_tiles(page)
    images = {}
    for macro in macros:
        dialog = dss_ui.open_macro(page, SALES, macro.label)
        if macro.macro_id in FORM_INTRO_FOLDERS:
            check_form_intro(dialog, macro)
        dss_ui.fill_form(dialog, macro.params, macro.form)
        shots = {"form": dss_ui.take_screenshot(page, dialog)}
        recap_dialog = dss_ui.run_from_dialog(dialog, macro.label)
        shots["recap"] = dss_ui.take_screenshot(page, recap_dialog)
        images.update({(macro.macro_id, name): build_readme_image(shots[name]) for name in macro.images})
        # The recap shown is the one of this run in the UI: its results, and its user.
        ui_recap = read_summary(recap_dialog.inner_html())
        differences += describe_differences(macro.label, macro.expected, macro.read_results(ui_recap))
        if ui_recap["run_by"] != ui_login.login:
            differences.append(f"The {macro.label} macro ran in the UI as {ui_recap['run_by']}, not {ui_login.login}.")

    assert not differences, "The recaps in the UI differ from what the README states:\n" + "\n".join(differences)
    page_edges = {
        f"{macro_id}/{name}": edges for (macro_id, name), png in images.items() if (edges := find_page_edges(png))
    }
    assert not page_edges, f"Lines of the page behind the dialog, inside the frame: {page_edges}"
    # All the images, or none: a failure above leaves the old ones as they were.
    write_readme_images(images)
