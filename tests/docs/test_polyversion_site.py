"""Versioned documentation site: the Polyversion driver, the chooser and the tag warning."""

from __future__ import annotations

import asyncio
import errno
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import tomllib
from datetime import UTC, datetime, timedelta
from pathlib import Path, PurePath
from types import ModuleType

import pytest
import sphinx_polyversion.git as polyversion_git
from jinja2 import Environment, FileSystemLoader, select_autoescape
from sphinx_polyversion.builder import Builder, BuildError
from sphinx_polyversion.environment import Environment as BuildEnvironment
from sphinx_polyversion.git import GitRef, GitRefType
from sphinx_polyversion.sphinx import CommandBuilder

from tools.site_install import install

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOCS = PROJECT_ROOT / "docs"
TEMPLATES = DOCS / "_templates"
POLY_PATH = DOCS / "poly.py"
# The fixture's main version and the tag that shares it are independent of the checkout.
MAIN_LABEL = "9.9.9"
MAIN_CHOOSER_LABEL = f"latest ({MAIN_LABEL})"
SHARED_TAG = "9.9.9"
OLDER_TAG = "0.1.0a3"
NOW = datetime(2026, 11, 25, tzinfo=UTC)


def _in_project_worktree() -> bool:
    """Return whether the project root is the top of its own Git worktree.

    A source archive may sit inside an unrelated parent checkout. Git commands would then
    resolve to that parent, so the top of the worktree has to match the project root.
    """
    if shutil.which("git") is None:
        return False
    found = subprocess.run(
        ("git", "rev-parse", "--show-toplevel"),
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    return found.returncode == 0 and Path(found.stdout.strip()).resolve() == PROJECT_ROOT


IN_PROJECT_WORKTREE = _in_project_worktree()
GIT_WORKTREE_REASON = "the project root is not its own Git worktree"


def _load_poly() -> ModuleType:
    """Load the Polyversion configuration without starting a build."""
    spec = importlib.util.spec_from_file_location("task4_docs_poly", POLY_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def poly(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """Return the configuration with a fixed main version, independent of the checkout."""
    module = _load_poly()
    monkeypatch.setattr(module, "_committed_version", lambda revision: MAIN_LABEL)
    return module


def _rev(name: str, type_: GitRefType, date: datetime = NOW) -> GitRef:
    """Return a Git reference carrying just what the driver reads from it."""
    kind = "heads" if type_ is GitRefType.BRANCH else "tags"
    return GitRef(name, name.rjust(40, "0"), f"refs/{kind}/{name}", type_, date)


MAIN = _rev("main", GitRefType.BRANCH)
SHARED = _rev(f"v{SHARED_TAG}", GitRefType.TAG, NOW + timedelta(hours=1))
OLDER = _rev(f"v{OLDER_TAG}", GitRefType.TAG, NOW - timedelta(days=1))


class _SnapshotProvider:
    """A version provider that exports prepared trees instead of Git worktrees."""

    def __init__(self, trees: dict[str, Path], revisions: list[GitRef]) -> None:
        self.trees = trees
        self.revisions = revisions

    def name(self, revision: GitRef) -> str:
        """Return the provider name of a revision."""
        return revision.name

    async def checkout(self, root: Path, destination: Path, revision: GitRef) -> None:
        """Copy the prepared tree for a revision into the driver's temporary directory."""
        shutil.copytree(self.trees[revision.name], destination, dirs_exist_ok=True)

    async def checkout_local(self, root: Path, destination: Path) -> None:
        """Not used by the versioned driver."""
        raise NotImplementedError

    async def retrieve(self, root: Path) -> tuple[GitRef, ...]:
        """Return the revisions selected for the fixture."""
        return tuple(self.revisions)


class _CannedBuilder(Builder[BuildEnvironment, None]):
    """Install one JSON site per revision, optionally failing or reserving a main path.

    The installation goes through the shared promotion contract, so a build replaces its
    output directory the way ``tools.build_docs`` does.
    """

    def __init__(self, failing: str | None = None, reserved: str | None = None, kind: str = "directory") -> None:
        self.failing = failing
        self.reserved = reserved
        self.kind = kind

    async def build(self, environment: BuildEnvironment, output_dir: Path, data: dict) -> None:
        """Install the revision's metadata as its site, or raise for the failing ref."""
        if self.failing is not None and data["current_name"] == self.failing:
            raise BuildError(f"{self.failing} failed")
        output_dir.parent.mkdir(parents=True, exist_ok=True)
        staging = Path(tempfile.mkdtemp(dir=output_dir.parent, prefix=".canned-site-"))
        staging.chmod(0o755)
        try:
            (staging / "index.html").write_text(json.dumps(data), encoding="utf-8")
            if self.reserved is not None and data["current_name"] == "":
                target = staging / self.reserved
                if self.kind == "file":
                    target.write_text("reserved", encoding="utf-8")
                elif self.kind == "symlink":
                    target.symlink_to(staging / "missing")
                else:
                    target.mkdir()
            install(staging, output_dir)
        finally:
            shutil.rmtree(staging, ignore_errors=True)


def _trees(tmp_path: Path, names: list[str]) -> dict[str, Path]:
    """Return one empty prepared tree per revision name."""
    trees = {}
    for name in names:
        tree = tmp_path / f"tree-{name}"
        tree.mkdir()
        trees[name] = tree
    return trees


def test_main_is_the_root_and_each_tag_is_a_sibling(tmp_path: Path, poly: ModuleType) -> None:
    destination = tmp_path / "versions"

    poly.build_site(
        _SnapshotProvider(_trees(tmp_path, ["main", f"v{SHARED_TAG}"]), [MAIN, SHARED]),
        _CannedBuilder(),
        destination,
    )

    root = json.loads((destination / "index.html").read_text(encoding="utf-8"))
    tagged = json.loads((destination / SHARED_TAG / "index.html").read_text(encoding="utf-8"))
    assert destination.joinpath("versions.json").is_file()
    assert root["current_name"] == ""
    assert root["frozen"] is False
    assert tagged["current_name"] == SHARED_TAG
    assert tagged["frozen"] is True


def test_a_tag_built_before_main_survives_main_replacing_its_directory(tmp_path: Path, poly: ModuleType) -> None:
    destination = tmp_path / "versions"

    poly.build_site(
        _SnapshotProvider(_trees(tmp_path, ["main", f"v{SHARED_TAG}"]), [SHARED, MAIN]),
        _CannedBuilder(),
        destination,
    )

    tagged = json.loads((destination / SHARED_TAG / "index.html").read_text(encoding="utf-8"))
    root = json.loads((destination / "index.html").read_text(encoding="utf-8"))
    assert tagged["current_name"] == SHARED_TAG
    assert root["current_name"] == ""


def test_labels_come_from_the_committed_main_revision_not_the_checkout(tmp_path: Path, poly: ModuleType) -> None:
    destination = tmp_path / "versions"

    poly.build_site(
        _SnapshotProvider(
            _trees(tmp_path, ["main", f"v{SHARED_TAG}", f"v{OLDER_TAG}"]),
            [OLDER, MAIN, SHARED],
        ),
        _CannedBuilder(),
        destination,
    )

    root = json.loads((destination / "index.html").read_text(encoding="utf-8"))
    shared = json.loads((destination / SHARED_TAG / "index.html").read_text(encoding="utf-8"))
    assert root["versions"] == shared["versions"]
    assert root["versions"] == [
        {"name": "", "label": MAIN_CHOOSER_LABEL},
        {"name": SHARED_TAG, "label": SHARED_TAG},
        {"name": OLDER_TAG, "label": OLDER_TAG},
    ]
    # The root build and the tag share a version, so the label is what tells them apart.
    assert root["versions"][0]["label"] != root["versions"][1]["label"]


@pytest.mark.skipif(not IN_PROJECT_WORKTREE, reason=GIT_WORKTREE_REASON)
def test_the_main_version_is_read_from_the_git_object() -> None:
    poly = _load_poly()
    missing = GitRef("main", "0" * 40, "refs/heads/main", GitRefType.BRANCH, NOW)

    with pytest.raises(subprocess.CalledProcessError) as failure:
        poly._committed_version(missing)

    assert "0" * 40 in failure.value.stderr


def test_a_failed_tag_keeps_the_previous_site(tmp_path: Path, poly: ModuleType) -> None:
    destination = tmp_path / "versions"
    destination.mkdir()
    (destination / "index.html").write_text("previous", encoding="utf-8")

    with pytest.raises(SystemExit, match=SHARED_TAG):
        poly.build_site(
            _SnapshotProvider(_trees(tmp_path, ["main", f"v{SHARED_TAG}"]), [MAIN, SHARED]),
            _CannedBuilder(failing=SHARED_TAG),
            destination,
        )

    assert (destination / "index.html").read_text(encoding="utf-8") == "previous"
    assert not (destination / SHARED_TAG).exists()
    assert [entry.name for entry in tmp_path.iterdir() if entry.name.startswith(".versions.")] == []


@pytest.mark.parametrize("kind", ["file", "directory", "symlink"])
def test_a_tag_path_reserved_by_main_output_fails_before_promotion(tmp_path: Path, poly: ModuleType, kind: str) -> None:
    destination = tmp_path / "versions"
    destination.mkdir()
    (destination / "index.html").write_text("previous", encoding="utf-8")

    with pytest.raises(SystemExit, match=SHARED_TAG):
        poly.build_site(
            _SnapshotProvider(_trees(tmp_path, ["main", f"v{SHARED_TAG}"]), [MAIN, SHARED]),
            _CannedBuilder(reserved=SHARED_TAG, kind=kind),
            destination,
        )

    assert (destination / "index.html").read_text(encoding="utf-8") == "previous"
    assert not (destination / SHARED_TAG).exists()


def test_a_failed_workspace_setup_leaves_no_directory_behind(
    tmp_path: Path, poly: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    destination = tmp_path / "versions"
    original = Path.chmod

    def fail_staging(self: Path, *args: object, **kwargs: object) -> None:
        if self.name == "site" or self.name.startswith(f".{destination.name}."):
            raise OSError("no space left")
        original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "chmod", fail_staging)

    with pytest.raises(OSError, match="no space left"):
        poly.build_site(
            _SnapshotProvider(_trees(tmp_path, ["main"]), [MAIN]),
            _CannedBuilder(),
            destination,
        )

    assert [entry.name for entry in tmp_path.iterdir() if entry.name.startswith(f".{destination.name}.")] == []


def test_a_cleanup_error_after_promotion_does_not_fail_the_build(
    tmp_path: Path, poly: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    destination = tmp_path / "versions"
    real_install = install
    promoted = False

    def install_then_mark(staging: Path, target: Path) -> None:
        nonlocal promoted
        real_install(staging, target)
        promoted = True

    monkeypatch.setattr("tools.site_install.install", install_then_mark)
    real_lstat = os.lstat

    def fail_workspace_removal(path: object, *args: object, **kwargs: object) -> os.stat_result:
        if promoted and Path(path).name.startswith(f".{destination.name}."):
            raise OSError(errno.EIO, "cleanup failed")
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(os, "lstat", fail_workspace_removal)

    poly.build_site(
        _SnapshotProvider(_trees(tmp_path, ["main", f"v{SHARED_TAG}"]), [MAIN, SHARED]),
        _CannedBuilder(),
        destination,
    )

    assert (destination / "index.html").is_file()
    assert (destination / SHARED_TAG / "index.html").is_file()


def test_a_ref_without_the_versioned_build_is_not_eligible(
    tmp_path: Path, poly: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    checked: list[PurePath] = []

    async def present(repo: Path, ref: GitRef, file: PurePath) -> bool:
        checked.append(file)
        return file.as_posix() != "docs/poly.py"

    monkeypatch.setattr(polyversion_git, "file_exists", present)
    provider = poly.provider()

    assert "docs/poly.py" in poly.ELIGIBLE_FILES
    assert not asyncio.run(provider.predicate(tmp_path, SHARED))
    assert checked == [PurePath(file) for file in poly.ELIGIBLE_FILES]


def _chooser_versions() -> list[dict[str, str]]:
    """Return the entries the chooser fixtures render: the root build and two tags."""
    return [
        {"name": "", "label": MAIN_CHOOSER_LABEL},
        {"name": SHARED_TAG, "label": SHARED_TAG},
        {"name": OLDER_TAG, "label": OLDER_TAG},
    ]


def _render_versions(versions: list[dict[str, str]] | None = None, **context: object) -> str:
    """Render the chooser template with the given page context."""
    environment = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape())
    return environment.get_template("versions.html").render(
        versions=_chooser_versions() if versions is None else versions,
        **context,
    )


def test_the_chooser_selects_the_current_version_on_a_main_page() -> None:
    rendered = _render_versions(pagename="guide/page", current_name="", frozen=False)

    assert '<option value="../" selected>' in rendered
    assert f'<option value="../{SHARED_TAG}/">{SHARED_TAG}</option>' in rendered
    assert f'<option value="../{OLDER_TAG}/">{OLDER_TAG}</option>' in rendered


def test_the_chooser_options_are_relative_to_a_nested_tag_page() -> None:
    rendered = _render_versions(pagename="guide/page", current_name=SHARED_TAG, frozen=True)

    assert f'<option value="../../{SHARED_TAG}/" selected>' in rendered
    assert f'<option value="../../">{MAIN_CHOOSER_LABEL}</option>' in rendered
    assert f'<option value="../../{OLDER_TAG}/">{OLDER_TAG}</option>' in rendered


def test_without_javascript_the_chooser_keeps_the_links() -> None:
    rendered = _render_versions(pagename="guide/page", current_name="", frozen=False)

    assert "<noscript>" in rendered
    assert f'<a href="../{SHARED_TAG}/">{SHARED_TAG}</a>' in rendered


def test_the_chooser_is_absent_with_one_version() -> None:
    rendered = _render_versions(
        versions=[{"name": "", "label": MAIN_CHOOSER_LABEL}],
        pagename="guide/page",
        current_name="",
        frozen=False,
    )

    assert rendered.strip() == ""


def test_the_chooser_is_absent_without_polyversion_metadata() -> None:
    environment = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape())

    assert environment.get_template("versions.html").render({}).strip() == ""


def _exported_paths(root: Path) -> list[str]:
    """Return the paths a clean Git export of the working source contains.

    Tracked files plus untracked files that Git does not ignore, minus paths removed from
    the working tree. Uncommitted implementation is therefore included, while local
    environments, caches, generated output and other ignored state are not.
    """
    listed = subprocess.run(
        ("git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"),
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return [entry for entry in listed.split("\0") if entry and ((root / entry).exists() or (root / entry).is_symlink())]


@pytest.mark.skipif(not IN_PROJECT_WORKTREE, reason=GIT_WORKTREE_REASON)
def test_the_snapshot_selection_is_a_clean_git_export() -> None:
    selected = _exported_paths(PROJECT_ROOT)

    assert "docs/poly.py" in selected
    assert "tools/site_install.py" in selected
    assert not any(
        path == "uv.lock" or path.startswith(("docs/_build/", ".venv/", ".pytest_cache/")) for path in selected
    )
    ignored = subprocess.run(
        ("git", "check-ignore", "--stdin", "-z"),
        cwd=PROJECT_ROOT,
        input="\0".join(selected),
        capture_output=True,
        text=True,
    )
    assert ignored.stdout == ""


def _snapshot(root: Path) -> Path:
    """Copy the Git-export selection of the working tree into a disposable tree."""
    destination = root / "tree"
    destination.mkdir()
    for entry in _exported_paths(PROJECT_ROOT):
        source = PROJECT_ROOT / entry
        target = destination / entry
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target, follow_symlinks=False)
    return destination


def _set_version(pyproject: Path, version: str) -> None:
    """Set the project version in a snapshot without assuming the checkout's version."""
    text = pyproject.read_text(encoding="utf-8")
    current = tomllib.loads(text)["project"]["version"]
    pyproject.write_text(text.replace(f'version = "{current}"', f'version = "{version}"', 1), encoding="utf-8")


@pytest.mark.integration
@pytest.mark.skipif(
    shutil.which("uv") is None or not IN_PROJECT_WORKTREE,
    reason="the exported refs are selected from the project worktree and built with uv",
)
def test_the_real_build_serves_main_at_the_root_and_a_tag_beside_it(tmp_path: Path, poly: ModuleType) -> None:
    snapshot = _snapshot(tmp_path)
    _set_version(snapshot / "pyproject.toml", MAIN_LABEL)
    destination = tmp_path / "site"

    poly.build_site(
        _SnapshotProvider({"main": snapshot, f"v{SHARED_TAG}": snapshot}, [MAIN, SHARED]),
        CommandBuilder(".", poly.BUILD_COMMAND),
        destination,
    )

    main_index = (destination / "index.html").read_text(encoding="utf-8")
    tag_index = (destination / SHARED_TAG / "index.html").read_text(encoding="utf-8")
    warning = f'This is the documentation for {SHARED_TAG}. The current documentation is <a href="../">here</a>.'
    assert warning in tag_index
    assert "version-warning" not in main_index
    assert tag_index.index("version-warning") < tag_index.index('<section id="cypher-dsl">')
    assert f'<option value="" selected>{MAIN_CHOOSER_LABEL}</option>' in main_index
    assert f'<option value="{SHARED_TAG}/">{SHARED_TAG}</option>' in main_index
    assert f'<a href="{SHARED_TAG}/">{SHARED_TAG}</a>' in main_index
    assert f'<option value="../{SHARED_TAG}/" selected>{SHARED_TAG}</option>' in tag_index
    assert f'<option value="../">{MAIN_CHOOSER_LABEL}</option>' in tag_index
    assert f'<a href="../">{MAIN_CHOOSER_LABEL}</a>' in tag_index
    assert (destination / "llms.txt").is_file()
    assert (destination / SHARED_TAG / "llms.txt").is_file()
