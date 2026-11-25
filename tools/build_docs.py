"""
Build the documentation in a staging directory and install it only after validation.

A Sphinx build writes over its output directory, so a page removed from the source can leave
its old HTML and Markdown behind. This tool removes that failure mode: the strict build and
the agent surface check both run against a fresh temporary directory, and the live site is
replaced in one directory move only after both succeed. A failed build or a failed check
leaves the previous site untouched.

The staging directory is created beneath the destination's parent, so the final move stays
on one filesystem. Run it through ``make docs`` or directly:

    uv run --group docs python -m tools.build_docs

``docs/poly.py`` runs the same command once per documentation version with ``--output``, so
each version is staged and checked before the versioned site is assembled.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import click

from tools.site_install import install

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SOURCE = PROJECT_ROOT / "docs"
DESTINATION = SOURCE / "_build" / "html"


def build_docs(source: Path, destination: Path) -> None:
    """Build ``source`` into staging, check it, then install it at ``destination``.

    The destination is not read or written until the build and the check have both
    succeeded. Its parent directory is created first so the staging directory can sit
    beside it.

    Args:
        source: Sphinx source directory.
        destination: Directory the validated site is installed into.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(dir=destination.parent, prefix=f".{destination.name}.staging-"))
    # The staging directory becomes the published site, so it must not keep the 0700 mode
    # mkdtemp gives a private temporary directory.
    staging.chmod(0o755)
    try:
        _run(sys.executable, "-m", "sphinx", "-W", "--keep-going", "-b", "html", str(source), str(staging))
        _run(sys.executable, "-m", "tools.check_agent_surfaces", "--output", str(staging))
        install(staging, destination)
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def _run(*command: str) -> None:
    """Run one command from the project root and fail on a non-zero status."""
    subprocess.run(command, check=True, cwd=PROJECT_ROOT)


@click.command()
@click.option(
    "--output",
    type=click.Path(file_okay=False, path_type=Path),
    default=DESTINATION,
    show_default=True,
    help="Directory the validated site is installed into.",
)
def main(output: Path) -> None:
    """Build and install the project documentation."""
    build_docs(SOURCE, output)


if __name__ == "__main__":
    main()
