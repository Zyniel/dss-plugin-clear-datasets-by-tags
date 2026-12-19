"""The MaintenanceMacro of "Report Dataset Tags": what the shared runner calls."""

from collections.abc import Callable
from typing import Any, Optional

from core.macro import MaintenanceMacro, WorkFailure
from core.record import RunRecord
from macros.report_dataset_tags.recap import (
    SUMMARY_COLUMNS,
    build_recap_page,
    build_summary_rows,
    describe_counts,
    describe_failures,
)
from macros.report_dataset_tags.report import run_report
from recap.page import RecapPage


class ReportDatasetTagsMacro(MaintenanceMacro):
    """Reports how the datasets of a project use tags. It changes nothing.

    Each method calls the function of the same name in report.py or recap.py.
    """

    id = "report-dataset-tags"
    label = "Report Dataset Tags"
    summary_columns = SUMMARY_COLUMNS

    def run(
        self,
        project: Any,
        project_key: str,
        config: dict[str, Any],
        summary_dataset_name: Optional[str],
        progress_callback: Callable[[int], None],
    ) -> dict[str, Any]:
        return run_report(project, project_key, config, progress_callback)

    def describe_counts(self, fields: dict[str, Any]) -> str:
        return describe_counts(fields)

    def build_summary_rows(self, fields: dict[str, Any]) -> list[list[str]]:
        return build_summary_rows(fields)

    def build_recap_page(self, fields: dict[str, Any], record: RunRecord) -> RecapPage:
        return build_recap_page(fields, record)

    def describe_failures(self, fields: dict[str, Any]) -> Optional[WorkFailure]:
        return describe_failures(fields)


MACRO = ReportDatasetTagsMacro()
