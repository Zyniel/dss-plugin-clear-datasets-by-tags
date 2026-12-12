"""Tests of the options of the form: their safe defaults."""

from typing import Any

import pytest

from core.options import RUN_OPTION_DEFAULTS
from macros.clear_datasets_by_tags.clearing import OPTION_DEFAULTS, read_options


def test_options_default_to_a_simulation_that_clears_shared_datasets_only() -> None:
    options = read_options({})

    assert options == {**OPTION_DEFAULTS, **RUN_OPTION_DEFAULTS}
    assert options["simulate"] is True
    assert options["purge_shared"] is True
    assert not options["purge_partitioned"]
    assert not options["purge_without_recipe"]


@pytest.mark.parametrize("option", ["purge_partitioned", "purge_without_recipe"])
@pytest.mark.parametrize("value", [None, "true", 1, "yes"])
def test_only_a_real_true_clears_partitioned_or_recipe_less_datasets(option: str, value: Any) -> None:
    assert read_options({option: value})[option] is False


@pytest.mark.parametrize("value", [None, "false", 0, "no"])
def test_only_a_real_false_skips_shared_datasets(value: Any) -> None:
    assert read_options({"purge_shared": value})["purge_shared"] is True


@pytest.mark.parametrize("value", [None, "false", 0, "no"])
def test_only_a_real_false_ends_the_simulation(value: Any) -> None:
    assert read_options({"simulate": value})["simulate"] is True


def test_the_run_options_are_read_too_and_the_summary_options_are_left_to_the_runner() -> None:
    options = read_options({"on_error": "STOP", "recap_dataset": "recap"})

    assert options == {**OPTION_DEFAULTS, "on_error": "STOP"}
