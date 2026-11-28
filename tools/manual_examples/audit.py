"""Audit the stored example texts against a Neo4j server.

The comparison test proves that a transcription renders the stored text, and nothing more:
both sides of that comparison belong to this repository. This module sends the text each entry
claims is valid to a server as ``EXPLAIN``, so a stored ``expected`` that no server accepts
cannot stand.

One text per entry is sent, the one the comparison uses: ``original`` for an ``unmodified``
entry and ``expected`` for a ``modified`` one. Entries are grouped by the release they declare,
and each group is served by ``neo4j:<version>-enterprise``. A group whose image will not start
fails; the audit never reports on another release.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from typing import TYPE_CHECKING

import click

from tools.check_cypher import StatementRejection, explain, new_container
from tools.manual_examples.lexing import SCAN

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from neo4j import Driver

_PARAMETER = re.compile(r"\$([A-Za-z_][A-Za-z0-9_]*)")


@dataclass(frozen=True)
class RejectedText:
    """One stored text that did not match the outcome the entry expects."""

    id: str
    text: str
    expected_code: str | None
    rejection: StatementRejection | None


@dataclass(frozen=True)
class TextAudit:
    """One declared release, the image that served it, and the outcome of its texts."""

    version: str
    image: str
    checked: int
    expected: int
    rejected: tuple[RejectedText, ...]


def parameters(text: str) -> dict[str, object]:
    """Return every ``$parameter`` in the text bound to `None`, ignoring quoted text and comments."""
    masked = list(text)
    for token in SCAN.finditer(text):
        if token.lastgroup in {"comment", "quoted"}:
            masked[token.start() : token.end()] = " " * (token.end() - token.start())
    return {name: None for name in _PARAMETER.findall("".join(masked))}


def _text(entry: dict[str, object]) -> str:
    """Return the text whose validity the entry claims."""
    return str(entry["expected"] if entry["status"] == "modified" else entry["original"])


def _expected_code(entry: dict[str, object]) -> str | None:
    """Return the rejection code the entry requires, or `None` when it requires acceptance."""
    rejection = entry.get("audit_rejection")
    return str(rejection["code"]) if isinstance(rejection, dict) else None


def group_by_version(
    entries: Iterable[dict[str, object]], statuses: Sequence[str], default_version: str
) -> dict[str, list[tuple[str, str, str | None]]]:
    """Return each selected entry's identifier, text and expected code, grouped by release."""
    groups: dict[str, list[tuple[str, str, str | None]]] = defaultdict(list)
    for entry in entries:
        if entry["status"] not in statuses:
            continue
        version = str(entry.get("server_version") or default_version)
        groups[version].append((str(entry["id"]), _text(entry), _expected_code(entry)))
    return {version: sorted(items) for version, items in sorted(groups.items())}


def check_texts(
    driver: Driver, items: Sequence[tuple[str, str, str | None]]
) -> tuple[int, int, tuple[RejectedText, ...]]:
    """Send every text as ``EXPLAIN`` and return the counts and the texts that do not match."""
    expected = 0
    rejected: list[RejectedText] = []
    for identifier, text, expected_code in items:
        outcome = explain(driver, f"EXPLAIN {text}", parameters(text))
        if expected_code is None:
            if outcome is not None:
                rejected.append(RejectedText(identifier, text, None, outcome))
        elif outcome is None or outcome.code != expected_code:
            rejected.append(RejectedText(identifier, text, expected_code, outcome))
        else:
            expected += 1
    return len(items), expected, tuple(rejected)


def audit_texts(entries: Iterable[dict[str, object]], statuses: Sequence[str], default_version: str) -> list[TextAudit]:
    """Audit every selected text on the release its entry declares."""
    reports: list[TextAudit] = []
    for version, items in group_by_version(entries, statuses, default_version).items():
        image = f"neo4j:{version}-enterprise"
        container = new_container(image)
        with container, container.get_driver(notifications_min_severity="OFF") as driver:
            driver.verify_connectivity()
            checked, expected, rejected = check_texts(driver, items)
        reports.append(TextAudit(version, image, checked, expected, rejected))
    return reports


def print_reports(reports: Sequence[TextAudit]) -> None:
    """Print one summary line per release, then every unexpected outcome."""
    for report in reports:
        accepted = report.checked - report.expected - len(report.rejected)
        click.echo(
            f"{report.image}: {report.checked} texts, {accepted} accepted, "
            f"{report.expected} expected rejections, {len(report.rejected)} rejected."
        )
    for report in reports:
        for rejected in report.rejected:
            click.echo("")
            click.echo(f"rejected: {rejected.id}")
            expected = "accepted" if rejected.expected_code is None else f"rejection {rejected.expected_code}"
            click.echo(f"  expected: {expected}")
            if rejected.rejection is None:
                click.echo("  actual:   accepted")
                continue
            lines = rejected.rejection.message.splitlines() or [""]
            click.echo(f"  actual:   {rejected.rejection.code}  {lines[0]}")
            for line in lines[1:]:
                click.echo(f"            {line}")
            for line in rejected.text.splitlines():
                click.echo(f"    {line}")
