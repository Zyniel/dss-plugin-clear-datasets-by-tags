"""The MaintenanceMacros of "Clear Datasets by Tags" and of its variant: what the shared runner calls."""

from collections.abc import Callable
from typing import Any, Optional

from core.macro import MaintenanceMacro, WorkFailure
from core.tags import TAG_TEXTS, TAGS_ONE_BY_ONE, TagForm
from macros.clear_datasets_by_tags.clearing import run_clearing
from macros.clear_datasets_by_tags.recap import (
    SUMMARY_COLUMNS,
    build_recap_page,
    build_recap_rows,
    describe_counts,
    describe_failures,
)
from recap.page import RecapPage

# The names of the two macros on the Macros page, as in their runnable.json. A test checks the forms.
LABEL = "Clear Datasets by Tags"
CSV_LABEL = "Clear Datasets by Tags (CSV)"


class ClearDatasetsByTagsMacro(MaintenanceMacro):
    """Clears the data of the datasets with the included tags, or of all datasets, except the excluded ones.

    Its form gives the tags typed one by one. Each method calls the function of the same name in clearing.py or
    recap.py.
    """

    id = "clear-datasets-by-tags"
    label = LABEL
    summary_columns = SUMMARY_COLUMNS
    tag_form = TagForm(TAGS_ONE_BY_ONE, TAG_TEXTS, CSV_LABEL)

    def run(
        self, project: Any, project_key: str, config: dict[str, Any], progress_callback: Callable[[int], None]
    ) -> dict[str, Any]:
        return run_clearing(project, project_key, config, progress_callback, self.tag_form)

    def describe_counts(self, recap: dict[str, Any]) -> str:
        return describe_counts(recap)

    def build_recap_rows(self, recap: dict[str, Any]) -> list[list[str]]:
        return build_recap_rows(recap)

    def build_recap_page(self, recap: dict[str, Any]) -> RecapPage:
        return build_recap_page(recap)

    def describe_failures(self, recap: dict[str, Any]) -> Optional[WorkFailure]:
        return describe_failures(recap)


class ClearDatasetsByTagsCsvMacro(ClearDatasetsByTagsMacro):
    """The variant of Clear Datasets by Tags whose form gives the tags as tag texts, separated by commas.

    It does the same work, with the same recap. See docs/adr/0007-a-macro-package-holds-a-macro-and-its-variants.md.
    """

    id = "clear-datasets-by-tags-csv"
    label = CSV_LABEL
    tag_form = TagForm(TAG_TEXTS, TAGS_ONE_BY_ONE, LABEL)


MACRO = ClearDatasetsByTagsMacro()
CSV_MACRO = ClearDatasetsByTagsCsvMacro()
