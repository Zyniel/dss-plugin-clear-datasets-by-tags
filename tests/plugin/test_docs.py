"""Tests of the docs: their links, the rows of the verification page they cite, and the words of the pages for users.

They read the pages as they are on disk, and give the file, the line and the text to fix. They say nothing of how well
a page is written: docs/dev/writing.md is for the writer and the reviewers.
"""

import posixpath
import re
import subprocess
from collections import Counter
from collections.abc import Collection
from pathlib import Path
from urllib.parse import unquote

import pytest

from support.dataiku_stub import ROOT
from support.markdown import CODE_SPAN, markdown_lines

# The pages for users and administrators that use only the words DSS shows, and everyday ones: see docs/dev/writing.md.
# To check one more page, add its path.
PAGES_FOR_USERS = [
    "README.md",
    "docs/admin-guide.md",
    "docs/install.md",
    "docs/macros/clear-datasets-by-tags/automation.md",
    "docs/macros/clear-datasets-by-tags/user-guide.md",
    "docs/macros/report-dataset-tags/automation.md",
    "docs/macros/report-dataset-tags/user-guide.md",
]
# The words of the glossary that DSS never shows, whatever their case, and in the plural too. "Protection" is an
# everyday word as well: it is left to the reviewers.
INTERNAL_WORDS = re.compile(r"\b(?:form tag|tag rules|tag text|foreign dataset|blocker)", re.IGNORECASE)

# What a link or an image leads to, in Markdown, such as [text](target "title") or [name]: target, or in HTML.
LINK_TARGET = re.compile(
    r'\]\(([^)\s]+)(?:\s+"[^"]*")?\)|^\s*\[[^\]]+\]:\s*(\S+)|<(?:a|img)\s[^>]*?(?:href|src)="([^"]+)"'
)
# The start of a link to a website or a mail: these links are not checked, so that the CI does not fail when a site is
# down.
SCHEME = re.compile(r"[a-z][a-z0-9+.-]*:", re.IGNORECASE)
HEADING = re.compile(r"#{1,6}\s+(.+?)\s*#*$")
# The old anchors that a page keeps for the links to a heading it renamed, such as <a id="tag-text"></a>.
ANCHOR = re.compile(r'<a\s[^>]*?(?:id|name)="([^"]+)"')

# The page whose rows other files cite by their number, such as "row 26" or "rows 46 to 51": a row that a file cites
# never goes, as the page says.
VERIFICATION = "docs/dev/verification.md"
ROW = re.compile(r"^\| (\d+) \|", re.MULTILINE)
CITED_ROWS = re.compile(r"\brows? (\d+(?:(?:, and |, | and | to |-)\d+)*)", re.IGNORECASE)

# Pages made by hand, which the links of the cases lead to. The line in a code block is no heading.
SAMPLE_PAGES = {
    "README.md": "# Read me\n",
    "docs/adr/0001.md": "# A decision\n",
    "docs/images/form.png": "",
    "docs/other.md": """# Other

## First steps: what you need
## Options
## Options
## The `keep` tag

<a id="old-name"></a>

```bash
# Not a heading
```
""",
}


def list_repository_files() -> list[str]:
    """Return the path, from the root, of each file of the repository: those that git tracks, or would add.

    Not the files that git ignores, such as the environment or the worktrees of Claude Code, which have pages too.
    """
    command = ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    output = subprocess.run(command, cwd=ROOT, capture_output=True, encoding="utf-8", check=True).stdout
    return sorted({path for path in output.split("\0") if (ROOT / path).is_file()})


REPOSITORY_FILES = list_repository_files()


def write_pages(root: Path, pages: dict[str, str]) -> list[str]:
    """Write pages made by hand, by their path from the root, and return these paths."""
    for path, text in pages.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")
    return list(pages)


def find_internal_words(root: Path, page: str) -> list[str]:
    """Return "<page>:<line>: <words>" for each of INTERNAL_WORDS outside the code of a page, headings included."""
    return [
        f"{page}:{number}: {words}"
        for number, line in markdown_lines((root / page).read_text(encoding="utf-8"))
        for words in INTERNAL_WORDS.findall(CODE_SPAN.sub("", line))
    ]


def format_heading_anchor(heading: str) -> str:
    """Return the anchor that GitHub gives a heading: "The `keep` tag" gives "the-keep-tag"."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)  # Of a link in the heading, only its text counts.
    return re.sub(r"[^\w\- ]", "", text.lower()).replace(" ", "-")


def read_anchors(text: str) -> set[str]:
    """Return what a link can lead to in a page: its headings and its anchors."""
    anchors = set()
    headings: Counter[str] = Counter()
    for _, line in markdown_lines(text):
        anchors.update(ANCHOR.findall(CODE_SPAN.sub("", line)))
        heading = HEADING.match(line)
        if heading:
            anchor = format_heading_anchor(heading.group(1))
            # GitHub numbers the next headings of the same name: "options", "options-1", "options-2".
            anchors.add(f"{anchor}-{headings[anchor]}" if headings[anchor] else anchor)
            headings[anchor] += 1
    return anchors


def describe_missing(root: Path, page: str, link: str, files: Collection[str]) -> str:
    """Return what is missing where a relative link of a page leads: the file, the heading or the anchor. Or "".

    The case of the name counts, as on GitHub and on the CI, which Windows alone would not tell.
    """
    path, _, anchor = link.partition("#")
    target = posixpath.normpath(posixpath.join(posixpath.dirname(page), unquote(path))) if path else page
    if target not in files:
        is_folder = any(file.startswith(f"{target}/") for file in files)
        return "" if is_folder else f"no file {target}"
    if anchor and target.endswith(".md") and anchor not in read_anchors((root / target).read_text(encoding="utf-8")):
        return f"no heading or anchor {anchor} in {target}"
    return ""


def find_broken_links(root: Path, page: str, files: Collection[str]) -> list[str]:
    """Return "<page>:<line>: <link>: <what is missing>" for each relative link of a page that leads nowhere.

    :param files: the paths of the files that a link can lead to, from the root
    """
    broken = []
    for number, line in markdown_lines((root / page).read_text(encoding="utf-8")):
        for match in LINK_TARGET.finditer(CODE_SPAN.sub("", line)):
            link = match.group(match.lastindex or 0)
            missing = "" if SCHEME.match(link) else describe_missing(root, page, link, files)
            if missing:
                broken.append(f"{page}:{number}: {link}: {missing}")
    return broken


def read_verification_rows() -> list[int]:
    """Return the number of each row of the verification page, in the order of the page."""
    return [int(row) for row in ROW.findall((ROOT / VERIFICATION).read_text(encoding="utf-8"))]


def find_missing_rows(text: str, rows: Collection[int]) -> list[int]:
    """Return each row number that a text cites and that is not in rows. "46 to 51" cites the six rows."""
    cited: list[int] = []
    for match in CITED_ROWS.finditer(text):
        for first, last in re.findall(r"(\d+)(?:(?: to |-)(\d+))?", match.group(1)):
            cited += range(int(first), int(last or first) + 1)
    return [row for row in cited if row not in rows]


@pytest.mark.parametrize(
    "link",
    [
        pytest.param("[a file](other.md)", id="file"),
        pytest.param("[a heading](other.md#first-steps-what-you-need)", id="heading"),
        pytest.param("[the second heading of this name](other.md#options-1)", id="repeated heading"),
        pytest.param("[a heading with code](other.md#the-keep-tag)", id="heading with code"),
        pytest.param("[an old anchor](other.md#old-name)", id="anchor"),
        pytest.param("[a heading of this page](#guide)", id="this page"),
        pytest.param("[a file above](../README.md)", id="file above"),
        pytest.param("[a folder](adr/)", id="folder"),
        pytest.param('[a title](other.md "The other page")', id="title"),
        pytest.param('<img src="images/form.png" alt="The form">', id="image in HTML"),
        pytest.param("[a website](https://example.com/missing.md#nowhere)", id="website"),
        pytest.param("[a mail](mailto:someone@example.com)", id="mail"),
        pytest.param("Write `[a name](missing.md)`.", id="code"),
        pytest.param("```\n[a name](missing.md)\n```", id="code block"),
    ],
)
def test_a_link_that_leads_somewhere_is_not_broken(link: str, tmp_path: Path) -> None:
    files = write_pages(tmp_path, {**SAMPLE_PAGES, "docs/guide.md": f"# Guide\n\n{link}\n"})

    assert find_broken_links(tmp_path, "docs/guide.md", files) == []


@pytest.mark.parametrize(
    ("link", "target", "missing"),
    [
        pytest.param("[a file](missing.md)", "missing.md", "no file docs/missing.md", id="file"),
        pytest.param("[a name in capitals](Other.md)", "Other.md", "no file docs/Other.md", id="case of the name"),
        pytest.param(
            "[a heading](other.md#gone)", "other.md#gone", "no heading or anchor gone in docs/other.md", id="heading"
        ),
        pytest.param(
            "[a heading in code](other.md#not-a-heading)",
            "other.md#not-a-heading",
            "no heading or anchor not-a-heading in docs/other.md",
            id="heading in a code block",
        ),
        pytest.param("[this page](#gone)", "#gone", "no heading or anchor gone in docs/guide.md", id="this page"),
        pytest.param("![an image](images/gone.png)", "images/gone.png", "no file docs/images/gone.png", id="image"),
        pytest.param(
            '<img src="images/gone.png" alt="">', "images/gone.png", "no file docs/images/gone.png", id="image in HTML"
        ),
        pytest.param(
            "[![a badge](https://example.com/badge.svg)](gone.md)", "gone.md", "no file docs/gone.md", id="badge"
        ),
        pytest.param('[a title](gone.md "The other page")', "gone.md", "no file docs/gone.md", id="title"),
        pytest.param("[the page]: gone.md", "gone.md", "no file docs/gone.md", id="reference"),
    ],
)
def test_a_link_that_leads_nowhere_is_broken(link: str, target: str, missing: str, tmp_path: Path) -> None:
    files = write_pages(tmp_path, {**SAMPLE_PAGES, "docs/guide.md": f"# Guide\n\n{link}\n"})

    assert find_broken_links(tmp_path, "docs/guide.md", files) == [f"docs/guide.md:3: {target}: {missing}"]


@pytest.mark.parametrize("page", [path for path in REPOSITORY_FILES if path.endswith(".md")])
def test_each_link_of_the_docs_leads_to_a_file_a_heading_or_an_anchor(page: str) -> None:
    assert find_broken_links(ROOT, page, REPOSITORY_FILES) == []


@pytest.mark.parametrize(
    ("text", "missing"),
    [
        pytest.param("DSS keeps the value (row 1).", [], id="row"),
        pytest.param("DSS keeps the value (row 9).", [9], id="missing row"),
        pytest.param("Rows 1, 8 and 9 of the page.", [8, 9], id="list"),
        pytest.param("Rows 1, 8, and 9 of the page.", [8, 9], id="list with a last comma"),
        pytest.param("The trials (rows 2 to 5).", [4, 5], id="range"),
        pytest.param("The trials (rows 2-5).", [4, 5], id="range with a dash"),
        pytest.param("A table of 9 rows, and one row per tag.", [], id="number of rows"),
    ],
)
def test_a_cited_row_that_does_not_exist_is_missing(text: str, missing: list[int]) -> None:
    assert find_missing_rows(text, {1, 2, 3}) == missing


@pytest.mark.parametrize(
    "path", [path for path in REPOSITORY_FILES if path.endswith(".md") or path.startswith("tests/integration/")]
)
def test_each_row_of_the_verification_page_that_is_cited_exists(path: str) -> None:
    missing = find_missing_rows((ROOT / path).read_text(encoding="utf-8"), read_verification_rows())

    assert not missing, f"{path} cites rows {missing}, which {VERIFICATION} does not have: put them back, short."


def test_each_row_of_the_verification_page_has_its_own_number() -> None:
    rows = Counter(read_verification_rows())

    assert [row for row, count in rows.items() if count > 1] == []


@pytest.mark.parametrize(
    ("line", "found"),
    [
        pytest.param("The tags you entered.", [], id="everyday words"),
        pytest.param("Read `blockers` in the JSON recap.", [], id="code"),
        pytest.param('```json\n{"blockers": []}\n```', [], id="code block"),
        pytest.param('See [how to paste tags](#tag-text).\n\n<a id="tag-text"></a>', [], id="old anchor"),
        pytest.param("A form tag on no dataset.", ["form tag"], id="form tag"),
        pytest.param("The tag rules say which.", ["tag rules"], id="tag rules"),
        pytest.param("## Tag text", ["Tag text"], id="heading"),
        pytest.param("- **Foreign datasets** are not shown.", ["Foreign dataset"], id="plural"),
        pytest.param("A blocker, then `code`, then a tag text.", ["blocker", "tag text"], id="two in a line"),
    ],
)
def test_an_internal_word_is_found_outside_code(line: str, found: list[str], tmp_path: Path) -> None:
    write_pages(tmp_path, {"guide.md": f"# Guide\n\n{line}\n"})

    assert find_internal_words(tmp_path, "guide.md") == [f"guide.md:3: {words}" for words in found]


@pytest.mark.parametrize("page", PAGES_FOR_USERS)
def test_the_pages_for_users_and_administrators_have_no_internal_word(page: str) -> None:
    assert find_internal_words(ROOT, page) == []
