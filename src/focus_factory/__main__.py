"""Entry point: `python -m focus_factory`."""

import platform

from focus_factory import __version__


def banner() -> str:
    return (
        f"focus-factory {__version__} | "
        f"Python {platform.python_version()} | {platform.system()}"
    )


if __name__ == "__main__":
    print(banner())
