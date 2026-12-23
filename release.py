"""Release tools: prepare a version, print notes, check a branch, update the stable branch. See docs/dev/releasing.md.

- `uv run python release.py prepare 1.1.0` sets the version in plugin.json, in its documentation link too, in
  pyproject.toml and in the guide link of each form intro, and turns the "## Unreleased" section of the CHANGELOG into
  "## 1.1.0 - <today>". Run `uv lock` after it. The README holds no version: a release never changes it. It
  first checks that it can prepare the version: its form, that it comes after the version of plugin.json, that origin
  has neither its tag nor its release branch, and the CHANGELOG.
- `uv run python release.py version` prints the version of the plugin, from plugin.json, and
  `uv run python release.py is-pre-release 1.1.0-beta` prints true for a pre-release, false for a version without
  -beta. The Release workflow publishes the version of the plugin, as a pre-release when it is one.
- `uv run python release.py notes 1.1.0 --ref 1.1.0 --repository owner/name` prints the notes of the version: its
  section of the CHANGELOG, with its relative links made absolute, so that they work on the release page.
- `uv run python release.py next-release-notes --ref main --repository owner/name` prints the notes of the next
  release, the "## Unreleased" section, the same way, or says that they are empty. The CI writes them to the summary
  of each run.
- `uv run python release.py check-branch release/1.1.0` fails when a release branch has notes of the next release:
  changes that reached it after Prepare release dated the notes. Any other branch passes.
- `uv run python release.py check-pull-request main HEAD` fails when the changes of HEAD since it left main change
  the plugin, and not the notes of the next release. The CI runs it on each pull request, but those of a release
  branch and those with the label no-changelog.
- `uv run python release.py update-stable dist/<plugin zip>` pushes the files of a plugin zip to the stable branch, as
  a commit named after its version, for the installs from Git. It changes nothing for a pre-release, or when the
  branch has this version or a newer one. The Release workflow runs it on the zip of the release.

The workflows of .github/workflows run them. Nothing here changes a file until every check has passed.
"""

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from collections.abc import Sequence
from pathlib import Path
from typing import Callable, NamedTuple, Optional

from build_plugin_zip import PLUGIN_FOLDERS, REPOSITORY, LinkTarget, with_absolute_links

ROOT = Path(__file__).resolve().parent
CHANGELOG_FILE = "CHANGELOG.md"
# The heading of the notes of the next release.
UNRELEASED = "## Unreleased"
# The branch of a release pull request is this prefix and the version, such as release/1.1.0. prepare-release.yml
# names the branch with the same prefix, and ci.yml and release.yml check it.
RELEASE_BRANCH_PREFIX = "release/"
# The stable branch: the files of the plugin zip of the last version that is no pre-release, for the installs from Git.
# See docs/adr/0010-a-branch-that-each-release-updates-serves-the-installs-from-git.md.
STABLE_BRANCH = "stable"
# The files and folders of the plugin: what the plugin zip holds, but its README and its license. A pull request that
# changes them adds to the notes of the next release. A folder ends with "/", for git and for the reader.
PLUGIN_PATHS = ["plugin.json", *(f"{folder}/" for folder in PLUGIN_FOLDERS)]
# The label of a pull request whose change adds nothing to the notes of the next release: the CI does not check
# them. ci.yml checks the same name. It is the name of the label on GitHub, so it stays: "changelog" means the file
# CHANGELOG.md, not the notes.
NO_CHANGELOG_LABEL = "no-changelog"
# A version is X.Y.Z, or X.Y.Z-beta for a pre-release, and nothing else. As in semantic versioning, which Dataiku
# recommends for a plugin, a number has no leading zero.
VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-beta)?")


class VersionPattern(NamedTuple):
    """The pattern that finds the version in a file, with the text around it, and the template that writes both."""

    pattern: str
    template: str


# The start of the URL of a file of the repository on GitHub. The version comes next: its tag.
FILE_URL_PREFIX = f"https://github.com/{REPOSITORY}/blob/"
# The patterns of the versions in each file: each one matches the whole line that holds the version. plugin.json has
# two: the version of the plugin, and the one of its documentation link, the README at the tag of the version, so that
# an installed version links its own README.
VERSION_PATTERNS = {
    "plugin.json": [
        VersionPattern(r'^    "version": "[^"]*",$', '    "version": "{}",'),
        VersionPattern(
            rf'^        "url": "{re.escape(FILE_URL_PREFIX)}[^/"]*/README\.md",$',
            f'        "url": "{FILE_URL_PREFIX}{{}}/README.md",',
        ),
    ],
    "pyproject.toml": [VersionPattern(r'^version = "[^"]*"$', 'version = "{}"')],
}
# The form intro of a macro: the text at the top of its form, which DSS reads from this file, next to its runnable.json.
# Each one has one guide link, at the start of a line of its own: a guide of the repository at the tag of the version,
# so that an installed version links the guide of that version. The line goes on after the version.
FORM_INTRO_FILE = "long-description.md"
FORM_INTRO_GLOB = f"python-runnables/*/{FORM_INTRO_FILE}"
# The start of the URL of the guide link, after `<p><a href="` at the start of the line, up to the slash after the
# version. The tests extend it to the end of the URL, so that they read each link that it rewrites, and read the version
# in its group `version`.
GUIDE_LINK_START = VersionPattern(
    rf'(?<=^<p><a href="){re.escape(FILE_URL_PREFIX)}(?P<version>[^/"]*)/', f"{FILE_URL_PREFIX}{{}}/"
)


class VersionOrder(NamedTuple):
    """Where a version comes in the order of versions: by its three numbers, then a pre-release first.

    So 1.0.2-beta comes before 1.0.2, which comes before 1.0.3-beta.
    """

    major: int
    minor: int
    patch: int
    without_beta: bool


class ReleaseError(Exception):
    """The release cannot go on. The message says why, and what to do."""


def parse_version(version: str) -> VersionOrder:
    """Return where a version comes in the order of versions.

    :raises ReleaseError: if it is not a version
    """
    match = VERSION.fullmatch(version)
    if not match:
        raise ReleaseError(f"{version!r} is not a version such as 1.1.0, or 1.1.0-beta for a pre-release.")
    return VersionOrder(int(match[1]), int(match[2]), int(match[3]), without_beta=not match[4])


def parse_plugin_version(plugin_text: str) -> str:
    """Return the version of the plugin, from the text of its plugin.json.

    :raises ReleaseError: if it is not a version
    """
    version: str = json.loads(plugin_text)["version"]
    try:
        parse_version(version)
    except ReleaseError as error:
        raise ReleaseError(f"plugin.json: {error}") from None
    return version


def read_plugin_version(root: Path) -> str:
    """Return the version of the plugin, from its plugin.json.

    :param root: the folder of the repository
    :raises ReleaseError: if it is not a version
    """
    return parse_plugin_version((root / "plugin.json").read_text(encoding="utf-8"))


def is_pre_release(version: str) -> bool:
    """Return whether a version is a pre-release: X.Y.Z-beta.

    :raises ReleaseError: if it is not a version
    """
    return not parse_version(version).without_beta


def run_git(root: Path, arguments: list[str], failure: str, environment: Optional[dict[str, str]] = None) -> str:
    """Run a git command, and return what it prints.

    :param root: the folder of the repository
    :param failure: the start of the message of the error, such as "Cannot read the tags and branches of origin"
    :param environment: variables that git gets in addition to those of this process
    :raises ReleaseError: if git fails, with `failure` and what git said
    """
    result = subprocess.run(
        ["git", *arguments],
        cwd=root,
        env={**os.environ, **(environment or {})},
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    if result.returncode != 0:
        raise ReleaseError(f"{failure}: {result.stderr.strip()}")
    return result.stdout


def read_remote_refs(root: Path, refs: list[str]) -> set[str]:
    """Return those of `refs`, such as refs/tags/1.1.0, that the remote origin of the repository has.

    :param root: the folder of the repository
    :raises ReleaseError: if git cannot read the refs of origin
    """
    output = run_git(root, ["ls-remote", "origin", *refs], "Cannot read the tags and branches of origin")
    # Each line is "<commit>\t<ref>". git matches the end of a ref, so keep only the refs asked for.
    return {line.partition("\t")[2] for line in output.splitlines()} & set(refs)


def changelog_section(changelog: str, heading: str) -> Optional[str]:
    """Return the text of the section whose heading is `heading`, or starts with `heading` and a space.

    None if there is no such section. The section ends at the next "## " heading.

    :param changelog: the text of the CHANGELOG
    """
    lines: list[str] = []
    found = False
    for line in changelog.splitlines(keepends=True):
        if line.startswith("## "):
            if found:
                break
            title = line.rstrip("\n")
            found = title == heading or title.startswith(heading + " ")
        elif found:
            lines.append(line)
    return "".join(lines).strip("\n") + "\n" if found else None


def read_notes(changelog: str, heading: str) -> Optional[str]:
    """Return the text of a section of the CHANGELOG, or None if it is missing or empty.

    :param changelog: the text of the CHANGELOG
    :param heading: the heading of the section, as for `changelog_section()`
    """
    section = changelog_section(changelog, heading)
    return section if section and section.strip() else None


def replace_match(text: str, pattern: str, replacement: str, file_name: str) -> str:
    """Replace the one match of `pattern`, a regular expression, in a text with `replacement`.

    :param file_name: the file of the text, for the message of the error
    :raises ReleaseError: if the pattern has no match, or several
    """
    new_text, count = re.subn(pattern, lambda _: replacement, text, flags=re.M)
    if count != 1:
        raise ReleaseError(f"{file_name}: expected one match of {pattern}, found {count}.")
    return new_text


def find_version_patterns(root: Path) -> dict[str, list[VersionPattern]]:
    """Return the patterns of the versions in each file of the repository that holds one, by path from its root.

    These are the files of VERSION_PATTERNS, then the form intros, found by their file name.

    :param root: the folder of the repository
    """
    form_intros = sorted(path.relative_to(root).as_posix() for path in root.glob(FORM_INTRO_GLOB))
    return {**VERSION_PATTERNS, **{name: [GUIDE_LINK_START] for name in form_intros}}


def replace_versions(text: str, file_name: str, version_patterns: Sequence[VersionPattern], version: str) -> str:
    """Return the text of a file, with `version` in place of each version that it holds.

    :param file_name: the file of the text, for the message of the error
    :raises ReleaseError: if one of the patterns finds no version, or several
    """
    for version_pattern in version_patterns:
        text = replace_match(text, version_pattern.pattern, version_pattern.template.format(version), file_name)
    return text


def prepare(root: Path, version: str, today: datetime.date) -> None:
    """Set the version in every file, and date the "## Unreleased" section of the CHANGELOG with it.

    :param root: the folder of the repository, whose remote origin has the tags and the branches of the versions
    :param today: the date of the section of the version
    :raises ReleaseError: if the version, or the one of plugin.json, is not a version; if the version does not come
        after the current one; if origin has its tag or its release branch, or git cannot read them; if the version
        already has a section; if the "## Unreleased" section is missing or empty; or if a file has none or several of
        what it replaces: the "## Unreleased" heading, the version, the documentation link of plugin.json, or
        the guide link of a form intro
    """
    order = parse_version(version)
    current = read_plugin_version(root)
    if order <= parse_version(current):
        raise ReleaseError(
            f"{version} is not after {current}, the version of plugin.json. Choose a later version: "
            "a pre-release such as 1.1.0-beta comes before 1.1.0."
        )

    branch = f"{RELEASE_BRANCH_PREFIX}{version}"
    tag_ref, branch_ref = f"refs/tags/{version}", f"refs/heads/{branch}"
    remote_refs = read_remote_refs(root, [tag_ref, branch_ref])
    if tag_ref in remote_refs:
        raise ReleaseError(f"The tag {version} exists: {version} is released, or abandoned. Choose a new version.")
    if branch_ref in remote_refs:
        raise ReleaseError(
            f"The branch {branch} exists: close its release pull request and delete the branch, "
            f"then prepare {version} again."
        )

    changelog = read_changelog(root)
    if changelog_section(changelog, f"## {version}") is not None:
        raise ReleaseError(f"{CHANGELOG_FILE} already has a section for {version}: choose a new version.")
    if read_notes(changelog, UNRELEASED) is None:
        raise ReleaseError(
            f'{CHANGELOG_FILE} has no "{UNRELEASED}" section, or it is empty: describe the changes there.'
        )

    new_texts = {
        CHANGELOG_FILE: replace_match(changelog, rf"^{UNRELEASED}$", f"## {version} - {today}", CHANGELOG_FILE)
    }
    for file_name, version_patterns in find_version_patterns(root).items():
        text = (root / file_name).read_text(encoding="utf-8")
        new_texts[file_name] = replace_versions(text, file_name, version_patterns, version)
    for file_name, text in new_texts.items():
        (root / file_name).write_text(text, encoding="utf-8")


def release_notes(changelog: str, version: str, links: LinkTarget) -> str:
    """Return the notes of a version, its section of the CHANGELOG, with its relative links made absolute.

    :param changelog: the text of the CHANGELOG
    :raises ReleaseError: if the CHANGELOG has no section for the version
    """
    notes = read_notes(changelog, f"## {version}")
    if notes is None:
        raise ReleaseError(f"{CHANGELOG_FILE} has no section for {version}.")
    return with_absolute_links(notes, links)


def next_release_notes(changelog: str, links: LinkTarget) -> str:
    """Return the notes of the next release with their relative links made absolute, or a sentence if they are empty.

    They are empty when nothing changed since the last release, and on a release branch, whose notes Prepare release
    dated.

    :param changelog: the text of the CHANGELOG
    """
    notes = read_notes(changelog, UNRELEASED)
    if notes is None:
        return f'The notes of the next release are empty: {CHANGELOG_FILE} has nothing under "{UNRELEASED}".\n'
    return with_absolute_links(notes, links)


def check_branch(changelog: str, branch: str) -> str:
    """Check that a release branch has no notes of the next release, and return what the check found.

    Prepare release dated them: notes of the next release on its branch are changes that reached it later, and that
    the notes of its version miss. Any other branch passes.

    :param changelog: the text of the CHANGELOG of the branch
    :param branch: such as release/1.1.0, or main
    :raises ReleaseError: if it is a release branch, and its notes of the next release are not empty
    """
    if not branch.startswith(RELEASE_BRANCH_PREFIX):
        return f"{branch} is not a release branch: its notes of the next release are not checked."
    if read_notes(changelog, UNRELEASED) is not None:
        version = branch.removeprefix(RELEASE_BRANCH_PREFIX)
        raise ReleaseError(
            f"The branch {branch} has notes of the next release: changes that {version} would ship untested, and "
            f"missing from its notes. Close its release pull request, delete the branch, and prepare {version} again."
        )
    return f"{branch} has no notes of the next release."


def read_changelog(root: Path) -> str:
    """Return the text of the CHANGELOG of the working tree.

    :param root: the folder of the repository
    """
    return (root / CHANGELOG_FILE).read_text(encoding="utf-8")


def read_changelog_at(root: Path, ref: str) -> str:
    """Return the text of the CHANGELOG at a commit or a branch of the repository.

    :param root: the folder of the git repository
    :raises ReleaseError: if git cannot read it
    """
    return run_git(root, ["show", f"{ref}:{CHANGELOG_FILE}"], f"Cannot read {CHANGELOG_FILE} at {ref}")


def check_pull_request(root: Path, base: str, head: str) -> str:
    """Check that a pull request that changes the plugin adds to the notes of the next release, and say what it found.

    The changes of the pull request are those of `head` since it left `base`, as GitHub shows them: from the last
    commit they have in common. The plugin is what PLUGIN_PATHS names.

    :param root: the folder of the git repository
    :param base: the branch that the pull request merges into, such as main, or a commit
    :param head: the branch of the pull request, or a commit
    :raises ReleaseError: if the pull request changes the plugin and not the notes of the next release; or if git
        cannot compare `head` with `base`, or read the CHANGELOG at their merge base or at `head`
    """
    failure = f"Cannot compare {head} with {base}"
    merge_base = run_git(root, ["merge-base", base, head], failure).strip()
    # -z: the names as they are, one after the other, even with unusual characters. --no-renames: a file moved out of
    # the plugin is a change of the plugin too.
    arguments = ["diff", "--name-only", "--no-renames", "-z", merge_base, head, "--", *PLUGIN_PATHS]
    plugin_files = [name for name in run_git(root, arguments, failure).split("\0") if name]
    if not plugin_files:
        paths = f"{', '.join(PLUGIN_PATHS[:-1])} or {PLUGIN_PATHS[-1]}"
        return f"The pull request changes nothing in {paths}: its notes of the next release are not checked."
    before = read_notes(read_changelog_at(root, merge_base), UNRELEASED)
    after = read_notes(read_changelog_at(root, head), UNRELEASED)
    if before != after:
        return "The pull request changes the plugin, and the notes of the next release."
    files = "".join(f"- {name}\n" for name in plugin_files)
    raise ReleaseError(
        f"The pull request changes the plugin, and not the notes of the next release. It changes:\n{files}"
        f'Describe the change under "{UNRELEASED}" in {CHANGELOG_FILE}: for users, or under "### For developers" if '
        f"users cannot notice it. If it adds nothing to these notes, add the label {NO_CHANGELOG_LABEL} to the pull "
        "request instead."
    )


def write_tree_of_zip(root: Path, zip_path: Path) -> str:
    """Store the files of a zip in the repository as a git tree, and return its id.

    It works in a temporary folder with an index of its own: the folder and the index of the repository do not change.

    :param root: the folder of the repository
    :raises ReleaseError: if git cannot store them
    """
    failure = f"Cannot store the files of {zip_path.name}"
    git_folder = run_git(root, ["rev-parse", "--absolute-git-dir"], failure).strip()
    with tempfile.TemporaryDirectory() as folder:
        files = Path(folder, "files")
        with zipfile.ZipFile(zip_path) as plugin_zip:
            plugin_zip.extractall(files)
        environment = {"GIT_DIR": git_folder, "GIT_WORK_TREE": str(files), "GIT_INDEX_FILE": str(Path(folder, "index"))}
        # Every file as it is: --force adds those that a .gitignore excludes, and git changes no line ending.
        add = ["-c", "core.autocrlf=false", "-c", "core.safecrlf=false", "add", "--all", "--force", "."]
        run_git(files, add, failure, environment)
        return run_git(files, ["write-tree"], failure, environment).strip()


def update_stable(root: Path, zip_path: Path) -> str:
    """Push the files of a plugin zip to the stable branch of origin, as a commit named after the version of the zip.

    The push is never forced: when the branch changed in between, it fails.

    :param root: the folder of the repository, whose files, index and current branch do not change
    :returns: what it did, or why the branch does not change
    :raises ReleaseError: if the zip is no plugin zip, or if git fails
    """
    try:
        with zipfile.ZipFile(zip_path) as plugin_zip:
            plugin_text = plugin_zip.read("plugin.json").decode("utf-8")
    except (OSError, KeyError, zipfile.BadZipFile) as error:
        raise ReleaseError(f"Cannot read plugin.json in the plugin zip {zip_path}: {error}") from None
    version = parse_plugin_version(plugin_text)
    if is_pre_release(version):
        return f"{version} is a pre-release: the branch {STABLE_BRANCH} never has one."

    stable_ref = f"refs/heads/{STABLE_BRANCH}"
    parent = []
    if read_remote_refs(root, [stable_ref]):
        failure = f"Cannot read the branch {STABLE_BRANCH} of origin"
        run_git(root, ["fetch", "--no-tags", "origin", stable_ref], failure)
        stable_commit = run_git(root, ["rev-parse", "FETCH_HEAD"], failure).strip()
        stable_version = parse_plugin_version(run_git(root, ["show", f"{stable_commit}:plugin.json"], failure))
        if stable_version == version:
            return f"The branch {STABLE_BRANCH} has {version} already: nothing to change."
        if parse_version(stable_version) > parse_version(version):
            return f"The branch {STABLE_BRANCH} has {stable_version}, which is newer than {version}: nothing to change."
        parent = ["-p", stable_commit]

    tree = write_tree_of_zip(root, zip_path)
    commit = run_git(root, ["commit-tree", tree, *parent, "-m", version], f"Cannot commit {version}").strip()
    run_git(root, ["push", "origin", f"{commit}:{stable_ref}"], f"Cannot push the branch {STABLE_BRANCH}")
    return f"The branch {STABLE_BRANCH} now has {version}."


def main(argv: Optional[list[str]] = None) -> None:
    """Run the command of the command line, such as prepare, version or notes: `--help` lists them.

    :param argv: the arguments, without the name of the script. Default: those of `sys.argv`.
    :raises SystemExit: with the reason, if the release cannot go on
    """
    parser = argparse.ArgumentParser(
        description="Prepare a release, read a version, print notes, check a branch or a pull request, update the "
        "stable branch. See docs/dev/releasing.md."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    prepare_command = commands.add_parser(
        "prepare", help="Check that the version can be prepared, set it, and date the CHANGELOG."
    )
    prepare_command.add_argument("version", help="Such as 1.1.0, or 1.1.0-beta for a pre-release.")
    prepare_command.add_argument("--date", type=datetime.date.fromisoformat, help="Default: today, in UTC.")
    version_command = commands.add_parser("version", help="Print the version of the plugin, from plugin.json.")
    is_pre_release_command = commands.add_parser(
        "is-pre-release", help="Print true if the version is a pre-release, such as 1.1.0-beta, else false."
    )
    is_pre_release_command.add_argument("version", help="Such as 1.1.0, or 1.1.0-beta.")
    notes_command = commands.add_parser("notes", help="Print the notes of a version, with absolute links.")
    notes_command.add_argument("version", help="The version whose notes to print.")
    next_release_notes_command = commands.add_parser(
        "next-release-notes", help='Print the notes of the next release, "## Unreleased", with absolute links.'
    )
    for command in (notes_command, next_release_notes_command):
        command.add_argument("--ref", required=True, help="The tag, branch or commit the links point to.")
        command.add_argument("--repository", required=True, help="owner/name on GitHub.")
    check_branch_command = commands.add_parser(
        "check-branch", help="Fail if a release branch has notes of the next release. Any other branch passes."
    )
    check_branch_command.add_argument("branch", help="Such as release/1.1.0, or main.")
    check_pull_request_command = commands.add_parser(
        "check-pull-request", help="Fail if a pull request changes the plugin, and not the notes of the next release."
    )
    check_pull_request_command.add_argument("base", help="The branch it merges into, such as main, or a commit.")
    check_pull_request_command.add_argument("head", help="Its branch, or a commit, such as HEAD.")
    update_stable_command = commands.add_parser(
        "update-stable", help="Push the files of a plugin zip to the stable branch, but not those of a pre-release."
    )
    update_stable_command.add_argument("zip", type=Path, help="The plugin zip of a release.")

    def run_prepare_command(args: argparse.Namespace) -> str:
        prepare(ROOT, args.version, args.date or datetime.datetime.now(datetime.timezone.utc).date())
        return f"Prepared {args.version}. Run `uv lock`, then commit.\n"

    # The function that runs each command, and returns what it prints. A command missing here fails with an
    # AttributeError, instead of running another one.
    runs: dict[argparse.ArgumentParser, Callable[[argparse.Namespace], str]] = {
        prepare_command: run_prepare_command,
        version_command: lambda _: f"{read_plugin_version(ROOT)}\n",
        # As the Release workflow passes it on: gh release create --prerelease=true.
        is_pre_release_command: lambda args: "true\n" if is_pre_release(args.version) else "false\n",
        notes_command: lambda args: release_notes(
            read_changelog(ROOT), args.version, LinkTarget(args.repository, args.ref)
        ),
        next_release_notes_command: lambda args: next_release_notes(
            read_changelog(ROOT), LinkTarget(args.repository, args.ref)
        ),
        check_branch_command: lambda args: f"{check_branch(read_changelog(ROOT), args.branch)}\n",
        check_pull_request_command: lambda args: f"{check_pull_request(ROOT, args.base, args.head)}\n",
        update_stable_command: lambda args: f"{update_stable(ROOT, args.zip)}\n",
    }
    for command, run in runs.items():
        command.set_defaults(run=run)
    args = parser.parse_args(argv)

    try:
        sys.stdout.write(args.run(args))
    except ReleaseError as error:
        raise SystemExit(f"error: {error}") from None


if __name__ == "__main__":
    main()
