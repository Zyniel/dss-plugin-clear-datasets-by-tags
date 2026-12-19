"""Tests of writing the summary dataset: its schema, the append mode, and never replacing other data."""

import pytest

from recap.dataset import format_flag, write_summary_dataset
from support.fakes import FakeSummaryDataset

COLUMNS = ["run_id", "dataset", "status"]
NEW_ROW = ["1", "ds", "DONE"]
EARLIER_ROW = ["0", "ds", "DONE"]


def test_format_flag() -> None:
    assert (format_flag(True), format_flag(False), format_flag(None)) == ("true", "false", "")


def test_a_new_empty_dataset_gets_the_schema_and_the_rows() -> None:
    dataset = FakeSummaryDataset()

    written = write_summary_dataset(dataset, COLUMNS, [NEW_ROW], keep_earlier_runs=True)

    assert written == 1
    assert dataset.schema == [{"name": column, "type": "string"} for column in COLUMNS]
    assert dataset.rows == [NEW_ROW]


def test_append_mode_adds_the_rows_with_the_append_mode_of_dss() -> None:
    dataset = FakeSummaryDataset(COLUMNS, [EARLIER_ROW])

    write_summary_dataset(dataset, COLUMNS, [NEW_ROW], keep_earlier_runs=True)

    # The earlier rows are never read (the fake fails if they are): DSS appends the new ones.
    assert dataset.spec_item["appendMode"] is True
    assert dataset.rows == [EARLIER_ROW, NEW_ROW]


def test_each_run_replaces_the_recap_when_append_mode_is_unchecked() -> None:
    dataset = FakeSummaryDataset(COLUMNS, [EARLIER_ROW])

    write_summary_dataset(dataset, COLUMNS, [NEW_ROW], keep_earlier_runs=False)

    assert dataset.spec_item["appendMode"] is False
    assert dataset.rows == [NEW_ROW]


@pytest.mark.parametrize("keep_earlier_runs", [True, False])
def test_a_dataset_holding_other_columns_is_never_written(keep_earlier_runs: bool) -> None:
    dataset = FakeSummaryDataset(["customer_id", "amount"], [["c1", "10"]])

    with pytest.raises(ValueError, match=r"other columns \(customer_id, amount\)"):
        write_summary_dataset(dataset, COLUMNS, [NEW_ROW], keep_earlier_runs)

    assert dataset.rows == [["c1", "10"]]


def test_a_run_without_rows_empties_the_dataset_when_append_mode_is_unchecked() -> None:
    # The dataset holds the last run only: a run that selected nothing leaves it empty.
    dataset = FakeSummaryDataset(COLUMNS, [EARLIER_ROW])

    assert write_summary_dataset(dataset, COLUMNS, [], keep_earlier_runs=False) == 0
    assert dataset.spec_item["appendMode"] is False
    assert dataset.rows == []


def test_a_run_without_rows_leaves_the_history_as_it_is() -> None:
    dataset = FakeSummaryDataset(COLUMNS, [EARLIER_ROW])

    assert write_summary_dataset(dataset, COLUMNS, [], keep_earlier_runs=True) == 0
    assert dataset.rows == [EARLIER_ROW]
