"""Compare rendered text with the example statements in the Cypher Manual.

Each entry below ``manual_examples/`` holds one statement copied from the manual at the revision
recorded in ``source.json``, together with the status a reviewer gave it. A transcribed entry is
rendered through the public API and the text is compared with the manual's own statement, or
with the text the entry records as an accepted equivalent. The comparison ignores comments,
whitespace runs, a trailing semicolon and whitespace next to brackets and separators; it does
not lowercase or rewrite syntax. No server is contacted.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from typing import Final

import pytest

from cypher_dsl import Configuration, Renderer
from tests.cypher_dsl.manual_examples import (
    EXAMPLES_DIR,
    Entry,
    load_pages,
    load_source,
    load_transcriptions,
)
from tools.manual_examples.lexing import normalise
from tools.manual_examples.review import STATUSES, TRANSCRIBED_STATUSES

REQUIRES_REASON: Final = frozenset({"modified", "untranscribed", "not-yet", "never", "not-a-statement"})

SOURCE = load_source()
PAGES = load_pages()
ENTRIES = [entry for page in PAGES.values() for entry in page["entries"]]
BY_ID = {entry["id"]: entry for entry in ENTRIES}
DEFAULT_VERSION = str(SOURCE["default_server_version"])
TRANSCRIBED = [entry for entry in ENTRIES if entry.get("status") in TRANSCRIBED_STATUSES]
TRANSCRIPTIONS = load_transcriptions()


def test_the_source_records_one_commit_and_known_statuses() -> None:
    assert str(SOURCE["repository"]).endswith("/neo4j/docs-cypher")
    assert SOURCE["branch"] == "cypher-25"
    assert re.fullmatch(r"[0-9a-f]{40}", str(SOURCE["commit"]))
    assert all(entry.get("status") in STATUSES for entry in ENTRIES)


def test_entry_identifiers_are_unique() -> None:
    assert len(BY_ID) == len(ENTRIES)


def test_each_file_names_its_own_page_and_entry_prefix() -> None:
    for path in sorted((EXAMPLES_DIR / "data").glob("**/*.json")):
        page = json.loads(path.read_text(encoding="utf-8"))
        named = path.relative_to(EXAMPLES_DIR / "data").with_suffix(".adoc").as_posix()
        assert page["page"] == named
        prefix = named.removesuffix(".adoc")
        assert all(entry["id"].startswith(f"{prefix}#") for entry in page["entries"])


def test_transcriptions_and_expectations_agree_with_the_status() -> None:
    transcribed = Counter(entry.get("transcription") for entry in TRANSCRIBED)
    assert set(TRANSCRIPTIONS) == set(transcribed)
    assert all(count == 1 for count in transcribed.values())
    assert all(not re.fullmatch(r"[^#]+#\d+(?:\.\d+)?", key) for key in TRANSCRIPTIONS)
    for entry in ENTRIES:
        status = entry.get("status")
        if status in TRANSCRIBED_STATUSES:
            assert entry["transcription"] in TRANSCRIPTIONS
        else:
            assert "transcription" not in entry
        if status == "modified":
            assert normalise(entry["expected"]) != normalise(entry["original"])
        else:
            assert "expected" not in entry
        if status in REQUIRES_REASON:
            assert entry.get("reason", "").strip()
        if status in {"not-yet", "never"}:
            assert entry.get("gap", "").strip()


@pytest.mark.parametrize("page", sorted(PAGES))
def test_a_page_is_either_wholly_reviewed_or_wholly_unreviewed(page: str) -> None:
    """A page carries no unclassified entry once any of its entries is classified."""
    entries = PAGES[page]["entries"]
    counts = Counter(entry.get("status") for entry in entries)
    assert counts["unclassified"] in (0, len(entries))


def test_the_status_counts_are_rebuilt_per_page() -> None:
    match_page = PAGES["clauses/match.adoc"]
    counts = Counter(entry.get("status") for entry in match_page["entries"])
    assert (counts["unmodified"], counts["modified"], counts["never"]) == (21, 3, 2)
    all_counts = Counter(entry.get("status", "unclassified") for entry in ENTRIES)
    remaining = sum(all_counts[status] for status in STATUSES - TRANSCRIBED_STATUSES - {"unclassified"})
    assert all_counts["unclassified"] == len(ENTRIES) - len(TRANSCRIBED) - remaining


@pytest.mark.parametrize("entry", TRANSCRIBED, ids=lambda entry: entry["id"])
def test_a_transcribed_entry_renders_the_expected_text(entry: Entry) -> None:
    """Render one transcription and compare it with the upstream source or its reviewed equivalent."""
    actual = (
        Renderer.get(Configuration(server_version=entry.get("server_version", DEFAULT_VERSION)))
        .render(TRANSCRIPTIONS[entry["transcription"]]())
        .cypher
    )
    expected = entry["original"] if entry["status"] == "unmodified" else entry["expected"]
    assert normalise(actual) == normalise(expected)
