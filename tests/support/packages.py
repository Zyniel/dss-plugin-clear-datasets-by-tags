"""The macro packages of python-lib, and the macros each one holds: a macro and its variants."""

import importlib

from core.macro import MaintenanceMacro
from support.dataiku_stub import ROOT

MACRO_PACKAGES = sorted(
    path.name for path in (ROOT / "python-lib" / "macros").iterdir() if (path / "__init__.py").is_file()
)


def list_macros(package: str) -> list[MaintenanceMacro]:
    """Return the macros a macro package holds: the instances of MaintenanceMacro it exports, such as MACRO."""
    module = importlib.import_module(f"macros.{package}")
    return [value for value in vars(module).values() if isinstance(value, MaintenanceMacro)]


def find_package(macro_id: str) -> str:
    """Return the macro package that holds the macro of this id, the name of its folder in python-runnables."""
    packages = [package for package in MACRO_PACKAGES if macro_id in [macro.id for macro in list_macros(package)]]
    assert len(packages) == 1, f"{macro_id}: in {packages}"
    return packages[0]
