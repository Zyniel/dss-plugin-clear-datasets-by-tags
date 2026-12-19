"""Read the Markdown files of the repository, for the tests of the docs."""

import re
from collections.abc import Iterator

# Code in a line, between one or more backquotes: it ends at the same number of them.
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)")


def markdown_lines(text: str) -> Iterator[tuple[int, str]]:
    """Yield the number and text of each line of Markdown, but its code blocks."""
    in_code = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_code = not in_code
        elif not in_code:
            yield number, line
