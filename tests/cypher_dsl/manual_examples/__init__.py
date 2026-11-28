"""Load the Cypher Manual example statements and name the shape of their JSON rows.

The JSON files mirror the upstream page tree. Extraction owns the identifier, block,
statement, role, original and status fields; a reviewer adds only the remaining status
fields. A transcription module mirrors its page file below ``transcriptions/``.
"""

from __future__ import annotations

import importlib.util
import json
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import TypedDict, cast

from cypher_dsl import Statement

EXAMPLES_DIR = Path(__file__).resolve().parent


class AuditRejection(TypedDict):
    """The rejection the server must return for a stored text, and why."""

    code: str
    reason: str


class Entry(TypedDict, total=False):
    """One Cypher block statement and the status a reviewer gave it."""

    id: str
    block: int
    statement: int
    role: str | None
    original: str
    status: str
    expected: str
    reason: str
    transcription: str
    server_version: str
    gap: str
    audit_rejection: AuditRejection


class Page(TypedDict):
    """One upstream page and every Cypher block statement it declares."""

    page: str
    entries: list[Entry]


def load_source() -> dict[str, object]:
    """Return the recorded upstream revision in ``source.json``."""
    return cast(dict[str, object], json.loads((EXAMPLES_DIR / "source.json").read_text(encoding="utf-8")))


def load_pages() -> dict[str, Page]:
    """Return every committed page file, keyed by its upstream page path."""
    pages: dict[str, Page] = {}
    for path in sorted((EXAMPLES_DIR / "data").glob("**/*.json")):
        page = cast(Page, json.loads(path.read_text(encoding="utf-8")))
        pages[page["page"]] = page
    return pages


def _load_module(path: Path) -> ModuleType:
    """Execute one transcription module and return it, rejecting a module without ``TRANSCRIPTIONS``."""
    name = "manual_example_transcriptions_" + "_".join(
        path.relative_to(EXAMPLES_DIR / "transcriptions").with_suffix("").parts
    )
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError(f"Cannot load {path}.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "TRANSCRIPTIONS"):
        raise ValueError(f"{path} does not define TRANSCRIPTIONS.")
    return module


def load_transcriptions() -> dict[str, Callable[[], Statement]]:
    """Return every transcription, keyed by ``<page>#<function name>``, from modules that mirror ``data/``."""
    registry: dict[str, Callable[[], Statement]] = {}
    data = EXAMPLES_DIR / "data"
    transcriptions = EXAMPLES_DIR / "transcriptions"
    expected: set[Path] = set()
    for path in sorted(data.glob("**/*.json")):
        relative = path.relative_to(data).with_suffix(".py")
        expected.add(relative)
        module_path = transcriptions / relative
        if not module_path.exists():
            continue
        module = _load_module(module_path)
        for identifier, transcription in module.TRANSCRIPTIONS.items():
            if identifier in registry:
                raise ValueError(f"{module_path} repeats transcription {identifier}.")
            registry[identifier] = transcription
    orphans = {
        path.relative_to(transcriptions)
        for path in transcriptions.glob("**/*.py")
        if path.name != "__init__.py" and path.relative_to(transcriptions) not in expected
    }
    if orphans:
        raise ValueError(f"transcriptions without a data page: {sorted(str(path) for path in orphans)}")
    return registry
