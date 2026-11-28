"""Compare two extracted sets of Cypher Manual examples and carry statuses forward.

`verify` compares the upstream-owned fields exactly. `compare` pairs entries by exact
original text first, in order and respecting multiplicity, so an identical entry at a
different index is moved. It then runs difflib over the leftovers and reports a
one-entry-to-one-entry replacement as changed; anything longer is removed plus added.
`merge` uses the same pairing and carries a status to an unchanged or moved entry.
"""

from __future__ import annotations

import difflib
from collections import Counter, defaultdict
from typing import Final, NamedTuple, TypedDict

Page = dict[str, object]
Entries = list[Page]
STATUSES: Final = frozenset(
    {"unclassified", "unmodified", "modified", "untranscribed", "not-yet", "never", "not-a-statement"}
)
TRANSCRIBED_STATUSES: Final = frozenset({"unmodified", "modified"})
VALID_TEXT_STATUSES: Final = ("unmodified", "modified")
_CARRIED = ("status", "expected", "reason", "transcription", "server_version", "gap")
_EXACT_FIELDS = ("id", "block", "statement", "role", "original")


class PageFile(TypedDict):
    """One page file, with its upstream path and extracted entries."""

    page: str
    entries: Entries


Examples = dict[str, PageFile]


class Change(NamedTuple):
    """One added, removed, changed or moved entry between two extractions."""

    kind: str
    page: str
    old: Page | None
    new: Page | None


class _Pair(NamedTuple):
    """One index pairing between two page entries."""

    kind: str
    old: int | None
    new: int | None


def status(entry: Page) -> str:
    """Return the status of one entry."""
    return str(entry["status"])


def _has_reviewed(committed: Examples, page: str) -> bool:
    """Return whether the committed page holds a reviewed entry."""
    return any(status(entry) != "unclassified" for entry in (committed[page]["entries"] if page in committed else []))


def _pair_entries(old: Entries, new: Entries) -> list[_Pair]:
    """
    Pair one page by text identity first, then one-to-one edits.

    Pass 1 walks the old entries in order and consumes each new occurrence of the same
    text in order, so multiplicity is preserved. A pair at the same index is unchanged and
    a pair at a different index is moved. Pass 2 runs difflib over the leftovers; a
    one-entry-to-one-entry replacement is changed and anything longer is removed plus
    added.
    """
    new_positions: dict[str, list[int]] = defaultdict(list)
    for index, entry in enumerate(new):
        new_positions[str(entry["original"])].append(index)
    used_old: set[int] = set()
    used_new: set[int] = set()
    next_new: dict[str, int] = defaultdict(int)
    pairs: list[_Pair] = []
    for old_index, entry in enumerate(old):
        text = str(entry["original"])
        positions = new_positions.get(text, [])
        offset = next_new[text]
        if offset < len(positions):
            new_index = positions[offset]
            next_new[text] = offset + 1
            used_old.add(old_index)
            used_new.add(new_index)
            pairs.append(_Pair("equal" if old_index == new_index else "moved", old_index, new_index))
    old_left = [index for index in range(len(old)) if index not in used_old]
    new_left = [index for index in range(len(new)) if index not in used_new]
    matcher = difflib.SequenceMatcher(
        a=[str(old[index]["original"]) for index in old_left],
        b=[str(new[index]["original"]) for index in new_left],
        autojunk=False,
    )
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            pairs.extend(_Pair("moved", old_left[i1 + offset], new_left[j1 + offset]) for offset in range(i2 - i1))
        elif tag == "replace" and i2 - i1 == 1 and j2 - j1 == 1:
            pairs.append(_Pair("changed", old_left[i1], new_left[j1]))
        else:
            pairs.extend(_Pair("removed", old_left[index], None) for index in range(i1, i2))
            pairs.extend(_Pair("added", None, new_left[index]) for index in range(j1, j2))
    return pairs


def _report_order(pair: _Pair) -> tuple[int, int]:
    """Order changed and moved first, then added, then removed within a page."""
    rank = {"changed": 0, "moved": 0, "added": 1, "removed": 2}[pair.kind]
    position = pair.new if pair.new is not None else pair.old
    return rank, position if position is not None else 0


def differences(committed: Examples, upstream: Examples) -> list[Change]:
    """Return every entry difference, paired by text identity before edits."""
    changes: list[Change] = []
    for page in sorted(set(committed) | set(upstream)):
        old = committed[page]["entries"] if page in committed else []
        new = upstream[page]["entries"] if page in upstream else []
        pairs = (pair for pair in _pair_entries(old, new) if pair.kind != "equal")
        for pair in sorted(pairs, key=_report_order):
            changes.append(
                Change(
                    pair.kind,
                    page,
                    old[pair.old] if pair.old is not None else None,
                    new[pair.new] if pair.new is not None else None,
                )
            )
    return changes


def verify(committed: Examples, upstream: Examples) -> list[str]:
    """
    Return one line per page or entry that differs in an upstream-owned field.

    Pages and entry identifiers are compared exactly, so a missing or extra page, a
    renumbered entry or a falsified block, statement, role or original is rebuilt. The
    status fields are not compared. This check is separate from `compare`, which
    matches text to describe review changes.
    """
    lines: list[str] = []
    for page in sorted(set(committed) | set(upstream)):
        if page not in committed:
            lines.append(f"added page {page}")
            continue
        if page not in upstream:
            lines.append(f"removed page {page}")
            continue
        expected = {str(entry["id"]): entry for entry in upstream[page]["entries"]}
        actual = {str(entry["id"]): entry for entry in committed[page]["entries"]}
        lines.extend(f"added {identifier}" for identifier in sorted(expected.keys() - actual.keys()))
        lines.extend(f"removed {identifier}" for identifier in sorted(actual.keys() - expected.keys()))
        for identifier in sorted(expected.keys() & actual.keys()):
            for field in _EXACT_FIELDS:
                if expected[identifier][field] != actual[identifier][field]:
                    lines.append(f"changed {identifier}: {field}")
    return lines


def compare(committed: Examples, upstream: Examples) -> tuple[list[str], int]:
    """
    Return the report lines and the number of reviewed entries that need attention.

    A page with a reviewed entry names every change; a changed entry shows its old and
    new Cypher plus the status and transcription it would lose. A moved entry is named with
    the status and transcription it keeps. A page with no reviewed entry prints one
    summary line using the same categories as the total. Pages with reviewed entries come
    first, then pages by path.
    """
    changes = differences(committed, upstream)
    grouped: dict[str, list[Change]] = defaultdict(list)
    for change in changes:
        grouped[change.page].append(change)
    lines: list[str] = []
    ordered = sorted(grouped, key=lambda page: (not _has_reviewed(committed, page), page))
    for page in ordered:
        page_changes = grouped[page]
        if not _has_reviewed(committed, page):
            added = sum(change.kind == "added" for change in page_changes)
            removed = sum(change.kind == "removed" for change in page_changes)
            changed = sum(change.kind == "changed" for change in page_changes)
            moved = sum(change.kind == "moved" for change in page_changes)
            lines.append(f"{page}: {added} added, {removed} removed, {changed} changed, {moved} moved")
            continue
        lines.append(f"{page}:")
        for change in page_changes:
            if change.kind == "added" and change.new is not None:
                lines.append(f"  added {change.new['id']}")
            elif change.kind == "removed" and change.old is not None:
                lines.append(f"  removed {change.old['id']}")
            elif change.kind == "moved" and change.old is not None and change.new is not None:
                transcription = (
                    f", transcription {change.old['transcription']}" if change.old.get("transcription") else ""
                )
                identifier = str(change.old["id"])
                if change.old["id"] != change.new["id"]:
                    identifier = f"{identifier} -> {change.new['id']}"
                lines.append(f"  moved {identifier} ({status(change.old)}{transcription})")
            elif change.old is not None and change.new is not None:
                transcription = (
                    f", transcription {change.old['transcription']}" if change.old.get("transcription") else ""
                )
                lines.append(f"  changed {change.old['id']} ({status(change.old)}{transcription})")
                lines += [f"    - {change.old['original']}", f"    + {change.new['original']}"]
    kinds = Counter(change.kind for change in changes)
    attention = sum(
        1
        for change in changes
        if change.old is not None and change.kind in {"removed", "changed"} and status(change.old) != "unclassified"
    )
    lines.append(
        f"summary: {kinds['added']} added, {kinds['removed']} removed, {kinds['changed']} changed, "
        f"{kinds['moved']} moved; {attention} reviewed entries need attention"
    )
    return lines, attention


def merge(committed: Examples, upstream: Examples) -> Examples:
    """Return upstream pages, carrying each status to an unchanged or moved entry."""
    merged: Examples = {}
    for page, value in sorted(upstream.items()):
        old = committed[page]["entries"] if page in committed else []
        new = value["entries"]
        carried: dict[int, Page] = {}
        for pair in _pair_entries(old, new):
            if pair.kind in {"equal", "moved"} and pair.old is not None and pair.new is not None:
                carried[pair.new] = old[pair.old]
        entries: Entries = []
        for index, entry in enumerate(new):
            kept = carried.get(index)
            carried_fields = {field: kept[field] for field in _CARRIED if field in kept} if kept else {}
            entries.append(dict(entry) | carried_fields)
        merged[page] = {"page": page, "entries": entries}
    return merged
