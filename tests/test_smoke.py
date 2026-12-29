"""Proves the package installs and runs. Real tests arrive with real code."""

from focus_factory import __version__
from focus_factory.__main__ import banner


def test_banner_reports_installed_version():
    assert banner().startswith(f"focus-factory {__version__} | Python 3.12.")
