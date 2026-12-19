"""The Clear Datasets by Tags macro and its variant: they clear the datasets with the included tags, not the excluded.

The variant, the Clear Datasets by Tags (CSV) macro, takes the tags as tag texts, separated by commas or line
breaks.

- clearing.py: the work. Reads the form, decides what to do with each dataset, then clears them.
- recap.py: what the recap and the summary dataset hold: JSON recap, HTML page, rows, failure message.
- macro.py: the two MaintenanceMacros that tie them together for the shared runner. They differ only by their form:
  the tags typed one by one, or as tag texts.
"""

from macros.clear_datasets_by_tags.macro import CSV_MACRO, MACRO

__all__ = ["CSV_MACRO", "MACRO"]
