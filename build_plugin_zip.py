"""Build the zip to upload in DSS: Plugins > Add plugin > Upload.

Run it with `uv run python build_plugin_zip.py`. It is also the build backend of pyproject.toml, so that
`uv build` stops with a message: uv builds Python wheels, and DSS installs a plugin zip.
"""

import json
import re
import zipfile
from pathlib import Path
from typing import Any, NamedTuple, NoReturn, Optional

# The paths are relative to this file, so that the script works from any folder.
ROOT = Path(__file__).resolve().parent

# The folders of the plugin, which the zip holds with all their files. release.py checks that a pull request that
# changes them adds to the notes of the next release.
PLUGIN_FOLDERS = ["python-lib", "python-runnables"]

# The repository on GitHub: owner/name. The README of the zip links to its files.
REPOSITORY = "Zyniel/dss-plugin-clear-datasets-by-tags"

# What a relative link is not: a URL, or an anchor of the same page.
NOT_RELATIVE = r"(?!https?://|mailto:|#)"
# A relative Markdown link.
RELATIVE_LINK = re.compile(rf"\]\({NOT_RELATIVE}([^)\s]+)\)")
# A relative image, in Markdown or in HTML: the text before its path, then its path.
RELATIVE_IMAGE = re.compile(rf'(!\[[^\]]*\]\(|<img\b[^>]*?\ssrc="){NOT_RELATIVE}([^)"\s]+)')

NOT_A_PACKAGE = (
    "This project is a plugin for Dataiku (DSS), not a Python package: uv build cannot make it.\n"
    "Build the plugin zip with: uv run python build_plugin_zip.py"
)


class LinkTarget(NamedTuple):
    """The files that relative links are made to point to: those of a repository on GitHub, at a ref."""

    repository: str  # On GitHub: owner/name.
    ref: str  # A tag, a branch or a commit.

    def url(self, path: str) -> str:
        """Return the URL of the page of a file at the ref, from its path relative to the root of the repository."""
        return f"https://github.com/{self.repository}/blob/{self.ref}/{path}"

    def image_url(self, path: str) -> str:
        """Return the URL of an image itself at the ref: `url()` gives the page of GitHub around it."""
        return f"https://github.com/{self.repository}/raw/{self.ref}/{path}"


def with_absolute_links(text: str, links: LinkTarget) -> str:
    """Return a Markdown text whose relative links and images point to `links`, to work outside the repository."""
    # The images first: the link of a Markdown image also matches RELATIVE_LINK.
    text = RELATIVE_IMAGE.sub(lambda match: f"{match[1]}{links.image_url(match[2])}", text)
    return RELATIVE_LINK.sub(lambda match: f"]({links.url(match[1])})", text)


def build_plugin_zip(folder: Path = ROOT / "dist") -> Path:
    """Build the plugin zip and return its path. Dataiku names plugin zips dss-plugin-<plugin id>-<version>.zip.

    The zip has no docs and no images: the links of its README lead to those of the tag of its version, on GitHub.

    :param folder: where to build it. The tests give a folder of their own, so that they never change a zip in use.
    """
    plugin = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
    zip_path = folder / f"dss-plugin-{plugin['id']}-{plugin['version']}.zip"
    zip_path.parent.mkdir(exist_ok=True)

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as plugin_zip:
        plugin_zip.write(ROOT / "plugin.json", "plugin.json")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        zipped_readme = with_absolute_links(readme, LinkTarget(REPOSITORY, ref=plugin["version"]))
        # from_file() keeps the date and the rights of the README, as write() does for the other files.
        readme_info = zipfile.ZipInfo.from_file(ROOT / "README.md", "README.md")
        plugin_zip.writestr(readme_info, zipped_readme.encode("utf-8"), zipfile.ZIP_DEFLATED)
        plugin_zip.write(ROOT / "LICENSE", "LICENSE")
        for plugin_folder in PLUGIN_FOLDERS:
            for path in sorted((ROOT / plugin_folder).rglob("*")):
                if path.is_file() and "__pycache__" not in path.parts:
                    plugin_zip.write(path, path.relative_to(ROOT).as_posix())
    return zip_path


# The hooks that uv build calls (PEP 517). They stop it: a wheel of this project would be of no use in DSS.
def build_sdist(sdist_directory: str, config_settings: Optional[dict[str, Any]] = None) -> NoReturn:
    """Stop uv build, which asks for a source package.

    :raises SystemExit: always, with how to build the plugin zip
    """
    raise SystemExit(NOT_A_PACKAGE)


def build_wheel(
    wheel_directory: str, config_settings: Optional[dict[str, Any]] = None, metadata_directory: Optional[str] = None
) -> NoReturn:
    """Stop uv build, which asks for a wheel.

    :raises SystemExit: always, with how to build the plugin zip
    """
    raise SystemExit(NOT_A_PACKAGE)


if __name__ == "__main__":
    print(build_plugin_zip())
