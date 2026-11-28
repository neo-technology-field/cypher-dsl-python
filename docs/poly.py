"""
Build every documentation version and install one site.

``sphinx-polyversion`` exports each eligible ref into a temporary tree and runs this file's
build command inside it, so every ref builds from the sources it contains. Each ref builds
through ``tools/build_docs.py``, which applies the strict Sphinx build and the agent surface
gate to that copy. Every ref, including ``main``, builds into its own private directory. The
sites are assembled into a fresh staging tree only after every ref has built, and that tree
replaces ``docs/_build/versions`` through the same promotion contract ``make docs`` uses.

A tag's own documentation code runs during its build, so release tags must be created only by
trusted maintainers. A tag is eligible when its tree carries ``docs/poly.py`` and its name is
one of the public PEP 440 forms the release workflow produces behind the leading ``v``. Epoch
and local versions are not accepted: PyPI cannot publish a local version, and an epoch carries
``!`` into the directory name.

Run it from the repository root:

    uvx sphinx-polyversion docs/poly.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Iterable
from pathlib import Path

from sphinx_polyversion import DefaultDriver
from sphinx_polyversion.builder import Builder
from sphinx_polyversion.environment import Environment
from sphinx_polyversion.git import Git, GitRef, GitRefType, file_predicate
from sphinx_polyversion.json import JSONable
from sphinx_polyversion.sphinx import CommandBuilder, Placeholder
from sphinx_polyversion.vcs import VersionProvider

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DESTINATION = PROJECT_ROOT / "docs" / "_build" / "versions"
MAIN = "main"
# This covers the public PEP 440 forms ``uv version --short`` can produce for a release:
# X.Y.Z, the pre-releases aN, bN, rcN and devN, and a post release. The release workflow
# tags that version verbatim behind a ``v``. A tag outside this set is not built, so a release
# version that cannot be tagged in one of these forms must be corrected before release.
TAG_PATTERN = r"v\d+(?:\.\d+)*(?:(?:a|b|rc)\d+)?(?:\.post\d+)?(?:\.dev\d+)?"
# A tag's tree supplies the Python that builds it, so a tag is only eligible when the tree
# carries the versioned layout itself. Tags created before that layout existed are skipped.
ELIGIBLE_FILES = ("docs/conf.py", "docs/poly.py")
VERSIONS = "versions.json"
BUILD_COMMAND = (
    "uv",
    "run",
    "--directory",
    Placeholder.SOURCE_DIR,
    "--group",
    "docs",
    "python",
    "-m",
    "tools.build_docs",
    "--output",
    Placeholder.OUTPUT_DIR,
)


def _name(rev: GitRef) -> str:
    """Return the output directory for a ref: the site root for main, its version for a tag."""
    return "" if rev.type_ is GitRefType.BRANCH else rev.name.removeprefix("v")


def _part_name(rev: GitRef) -> str:
    """Return the private build directory for a ref, so no ref builds into another's output."""
    return MAIN if rev.type_ is GitRefType.BRANCH else _name(rev)


def _label(rev: GitRef, main_version: str) -> str:
    """Return the label a ref shows in the chooser.

    The root build carries the version it was built from, so the same version as a release
    tag stays distinguishable from the snapshot that tag froze.
    """
    return f"latest ({main_version})" if rev.type_ is GitRefType.BRANCH else _name(rev)


def _committed_version(rev: GitRef) -> str:
    """Return the version in a revision's ``pyproject.toml``, read from its Git object.

    The checkout at hand is not necessarily the main revision that the driver builds.
    """
    shown = subprocess.run(
        ("git", "show", f"{rev.obj}:pyproject.toml"),
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return tomllib.loads(shown.stdout)["project"]["version"]


def _data(driver: DefaultDriver, rev: GitRef, _env: Environment) -> JSONable:
    """Return the version list and the current position for one exported ref."""
    branches = [target for target in driver.targets if target.type_ is GitRefType.BRANCH]
    tags = sorted(
        (target for target in driver.targets if target.type_ is GitRefType.TAG),
        key=lambda target: target.date,
        reverse=True,
    )
    main_version = _committed_version(branches[0]) if branches else ""
    return {
        "versions": [{"name": _name(target), "label": _label(target, main_version)} for target in (*branches, *tags)],
        "current_name": _name(rev),
        "current_label": _label(rev, main_version),
        "frozen": rev.type_ is GitRefType.TAG,
    }


def provider() -> Git:
    """Return the Git provider that selects main and version tags carrying the versioned layout."""
    return Git(branch_regex=MAIN, tag_regex=TAG_PATTERN, predicate=file_predicate(ELIGIBLE_FILES))


def build_site(
    vcs: VersionProvider[GitRef],
    builder: Builder[Environment, None],
    destination: Path,
) -> None:
    """Build every ref into one private workspace and install the assembled site on success."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    # The workspace is scratch. Once _install has replaced the site, a failure to remove the
    # workspace must not turn a valid build into a failed one; a leftover private directory is
    # harmless, and the deployment must be allowed to upload the installed site.
    with tempfile.TemporaryDirectory(
        dir=destination.parent, prefix=f".{destination.name}.", ignore_cleanup_errors=True
    ) as workspace:
        parts = Path(workspace) / "parts"
        site = Path(workspace) / "site"
        parts.mkdir()
        site.mkdir()
        site.chmod(0o755)
        driver = DefaultDriver(
            PROJECT_ROOT,
            parts,
            vcs=vcs,
            builder=builder,
            env=Environment,
            namer=_part_name,
            data_factory=_data,
        )
        driver.run(sequential=True)
        _check_builds(driver)
        _check_reserved(parts, driver.targets)
        _compose(parts, site, driver.targets)
        _install(site, destination)


def _check_builds(driver: DefaultDriver) -> None:
    """Fail unless every target built and main is present for the site root."""
    built = {_part_name(rev) for rev in driver.builds}
    failed = sorted(_part_name(rev) for rev in driver.targets if _part_name(rev) not in built)
    if failed:
        raise SystemExit(f"documentation build failed for: {', '.join(failed)}")
    if not any(rev.type_ is GitRefType.BRANCH for rev in driver.targets):
        raise SystemExit(f"refusing to publish: no {MAIN} ref is the site root")


def _check_reserved(parts: Path, targets: Iterable[GitRef]) -> None:
    """Fail when a tag URL or the metadata file already exists in main's output."""
    main = next(rev for rev in targets if rev.type_ is GitRefType.BRANCH)
    root = parts / _part_name(main)
    names = [*sorted(_name(rev) for rev in targets if rev.type_ is GitRefType.TAG), VERSIONS]
    for name in names:
        reserved = root / name
        if reserved.exists() or reserved.is_symlink():
            raise SystemExit(f"refusing to compose: main output already contains {name}")


def _compose(parts: Path, staging: Path, targets: Iterable[GitRef]) -> None:
    """Move main's site to the staging root and every tag's site to its version directory."""
    main = next(rev for rev in targets if rev.type_ is GitRefType.BRANCH)
    for entry in (parts / _part_name(main)).iterdir():
        shutil.move(str(entry), str(staging / entry.name))
    for rev in targets:
        if rev.type_ is GitRefType.TAG:
            shutil.move(str(parts / _part_name(rev)), str(staging / _name(rev)))
    versions = parts / VERSIONS
    if versions.is_file():
        shutil.move(str(versions), str(staging / versions.name))


def _install(staging: Path, destination: Path) -> None:
    """Install the composed site with the promotion contract ``make docs`` uses."""
    # sphinx-polyversion loads this file by path, so the repository root is not on sys.path
    # and the project package is not installed. The installer is controller code, taken from
    # the main checkout rather than from an exported tag.
    if str(PROJECT_ROOT) not in sys.path:
        sys.path.insert(0, str(PROJECT_ROOT))
    from tools.site_install import install

    install(staging, destination)


def main() -> None:
    """Build every eligible ref and replace the versioned site."""
    build_site(provider(), CommandBuilder(".", BUILD_COMMAND), DESTINATION)


# sphinx-polyversion imports this file under its own stem, so that is the build entry point.
# Any other import, including a test, leaves the site alone.
if __name__ == Path(__file__).stem:
    main()
