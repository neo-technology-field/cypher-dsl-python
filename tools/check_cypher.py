"""
Audit the Cypher the offline suite renders against a disposable Neo4j Enterprise container.

Each distinct statement and binding is sent as ``EXPLAIN <statement>`` to a container from ``AUDIT_IMAGE``.
Acceptance is the default. A wrong code, an unexpected acceptance and an unmarked rejection fail.
Shared inputs are checked once and keep every source. Statement errors and a missing procedure are
rejections. Transport, authentication, driver and no-plan failures stop the audit and exit non-zero.
"""

from __future__ import annotations

import secrets
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

import click
import pytest

import tools.record_cypher as recorder
from tools.record_cypher import RecordedRender

if TYPE_CHECKING:
    from neo4j import Driver
    from testcontainers.community.neo4j import Neo4jContainer

AUDIT_IMAGE = "neo4j:enterprise"
_STATEMENT_ERROR_PREFIX = "Neo.ClientError.Statement."
_PROCEDURE_NOT_FOUND = "Neo.ClientError.Procedure.ProcedureNotFound"
_SEARCH_INDEX_SETUP = (
    """CREATE VECTOR INDEX moviePlots IF NOT EXISTS
FOR (m:Movie) ON m.embedding
WITH [m.rating]
OPTIONS {
  indexConfig: {
    `vector.similarity_function`: 'cosine',
    `vector.dimensions`: 3,
    `vector.quantization.type`: 'none'
  }
}""",
    """CREATE VECTOR INDEX reviewEmbeddings IF NOT EXISTS
FOR ()-[r:REVIEWED]-() ON r.embedding
OPTIONS {
  indexConfig: {
    `vector.similarity_function`: 'cosine',
    `vector.dimensions`: 3,
    `vector.quantization.type`: 'none'
  }
}""",
    """CREATE FULLTEXT INDEX namesAndTeams IF NOT EXISTS
FOR (n:Employee|Manager) ON EACH [n.name, n.team]
OPTIONS {indexConfig: {`fulltext.analyzer`: 'english'}}""",
    """CREATE FULLTEXT INDEX communications IF NOT EXISTS
FOR ()-[r:REVIEWED|EMAILED]-() ON EACH [r.message]
OPTIONS {indexConfig: {`fulltext.analyzer`: 'english'}}""",
)
_AWAIT_INDEXES = "CALL db.awaitIndexes()"


class AuditError(RuntimeError):
    """A setup or infrastructure failure that is not evidence of a Cypher rejection."""


class ContradictoryExpectation(AuditError):
    """Two records share an input but disagree about the outcome it must have."""


@dataclass(frozen=True)
class StatementRejection:
    """The Neo4j status code and diagnostic for a rejected statement."""

    code: str
    message: str


@dataclass(frozen=True)
class AuditCheck:
    """One distinct statement and binding, every source that rendered it, and the outcome."""

    cypher: str
    parameters: dict[str, object]
    expected_code: str | None
    sources: tuple[tuple[str, str | None], ...]
    actual: StatementRejection | None

    @property
    def kind(self) -> str:
        """Return the outcome category this check falls into."""
        if self.expected_code is None:
            return "accepted" if self.actual is None else "unexpected rejection"
        if self.actual is None:
            return "unexpected acceptance"
        return "expected rejection" if self.actual.code == self.expected_code else "unexpected rejection"

    def describe(self) -> str:
        """Return every detail a failing audit prints for this check."""
        expected = "accepted" if self.expected_code is None else f"rejection {self.expected_code}"
        actual = "accepted" if self.actual is None else f"{self.actual.code} {self.actual.message}".strip()
        lines = [
            f"{self.kind}: {self.cypher}",
            f"  bindings: {self.parameters!r}",
            f"  expected: {expected}",
            f"  actual: {actual}",
            "  sources:",
        ]
        lines.extend(
            f"    {source or '(no owning test)'}{f': {reason}' if reason else ''}" for source, reason in self.sources
        )
        return "\n".join(lines)


@dataclass(frozen=True)
class AuditReport:
    """The checks, the four outcome counts and every contributing source."""

    checks: tuple[AuditCheck, ...]
    accepted: int
    expected_rejections: int
    unexpected_rejections: int
    unexpected_acceptances: int

    @property
    def checked(self) -> int:
        return len(self.checks)

    @property
    def mismatches(self) -> tuple[AuditCheck, ...]:
        return tuple(check for check in self.checks if check.kind.startswith("unexpected"))

    @property
    def sources(self) -> tuple[str, ...]:
        return tuple(source for check in self.checks for source, _ in check.sources)


def audit_records(
    records: Sequence[RecordedRender],
    explain: Callable[[str, dict[str, object]], StatementRejection | None],
) -> AuditReport:
    """
    Compare every recorded render with the outcome the server reports.

    Records that share the exact text and effective binding are checked once. Every source stays
    in the report. `explain` returns `None`, a `StatementRejection`, or raises for infrastructure.

    Args:
        records: The renders the recorder captured during the session.
        explain: Receives the full ``EXPLAIN`` command and the effective bindings.
    """
    checks: list[AuditCheck] = []
    for group in _group_records(records):
        first = group[0]
        bindings = _effective_bindings(first)
        expected_code = _agreed_code(group)
        actual = explain(f"EXPLAIN {first.cypher}", dict(bindings))
        sources = tuple(
            (item.source, item.expected_rejection.reason if item.expected_rejection else None) for item in group
        )
        checks.append(AuditCheck(first.cypher, bindings, expected_code, sources, actual))
    kinds = Counter(check.kind for check in checks)
    return AuditReport(
        tuple(checks),
        kinds["accepted"],
        kinds["expected rejection"],
        kinds["unexpected rejection"],
        kinds["unexpected acceptance"],
    )


def _effective_bindings(record: RecordedRender) -> dict[str, object]:
    """Return the bindings to send, with `None` for every unbound name."""
    bindings = dict(record.parameters)
    bindings.update({name: None for name in record.unbound_parameters if name not in bindings})
    return bindings


def _group_records(records: Sequence[RecordedRender]) -> list[list[RecordedRender]]:
    """Group records by exact text and the repr of their sorted effective bindings."""
    groups: dict[tuple[str, str], list[RecordedRender]] = {}
    for record in records:
        key = (record.cypher, repr(sorted(_effective_bindings(record).items())))
        groups.setdefault(key, []).append(record)
    return list(groups.values())


def _agreed_code(records: Sequence[RecordedRender]) -> str | None:
    """Return the code every source agrees on, or fail on a contradiction."""
    rejected = [record.expected_rejection for record in records if record.expected_rejection is not None]
    labels = ", ".join(record.source or "(no owning test)" for record in records)
    if rejected and len(rejected) != len(records):
        raise ContradictoryExpectation(f"Records for the same input disagree on whether it is accepted: {labels}")
    codes = {item.code for item in rejected}
    if len(codes) > 1:
        raise ContradictoryExpectation(
            f"Records for the same input name different rejection codes {sorted(codes)}: {labels}"
        )
    return rejected[0].code if rejected else None


def collect_records(paths: Sequence[str] | None = None) -> list[RecordedRender]:
    """
    Run the offline suite with the recorder and return every render it captured.

    The recorder is passed to ``pytest.main`` as a plugin object, so a module already imported is
    not loaded again by name. A pytest failure and an empty record set abort before a container
    starts. A recorded render is compared with the manual text by the suite and is not audited
    against the server, so the manual-examples test is excluded from the default selection.

    Args:
        paths: Test paths to collect. Defaults to the project's unit suite without the manual
            examples.
    """
    selected = (
        list(paths) if paths is not None else ["tests/cypher_dsl", "--ignore=tests/cypher_dsl/test_manual_examples.py"]
    )
    recorder.RECORDS.clear()
    exit_code = pytest.main(
        ["-q", "--no-header", "-p", "no:cacheprovider", "--record-cypher", *selected],
        plugins=[recorder],
    )
    if exit_code != pytest.ExitCode.OK:
        raise AuditError("The unit suite did not pass, so there are no renders worth auditing.")
    records = list(recorder.RECORDS)
    if not records:
        raise AuditError("The recorder collected no statements, so there is nothing to audit.")
    return records


def explain(driver: Driver, command: str, parameters: dict[str, object]) -> StatementRejection | None:
    """
    Run one ``EXPLAIN`` and classify its outcome.

    Statement errors and a missing procedure are rejections. Any other server, transport,
    authentication or driver failure raises `AuditError`, as does a result without a plan.
    """
    from neo4j.exceptions import DriverError, Neo4jError

    try:
        result = driver.execute_query(command, parameters_=parameters, database_="neo4j")
    except DriverError as error:
        raise AuditError(f"Neo4j driver failure during {command}: {error}") from error
    except Neo4jError as error:
        code = error.code or ""
        message = error.message or str(error)
        if code.startswith(_STATEMENT_ERROR_PREFIX) or code == _PROCEDURE_NOT_FOUND:
            return StatementRejection(code=code, message=message)
        raise AuditError(
            f"Neo4j returned {code or 'an unknown status'} during EXPLAIN, so the statement's validity is unknown: "
            f"{message}"
        ) from error
    except Exception as error:
        raise AuditError(f"Neo4j failed during {command}: {error}") from error
    if result.summary.plan is None:
        raise AuditError(f"Neo4j returned no plan for {command}.")
    return None


def new_container(image: str = AUDIT_IMAGE) -> Neo4jContainer:
    """Return a stopped container for ``image`` with ephemeral credentials and licence acceptance."""
    from testcontainers.community.neo4j import Neo4jContainer

    return Neo4jContainer(image, username="neo4j", password=secrets.token_urlsafe(32)).with_env(
        "NEO4J_ACCEPT_LICENSE_AGREEMENT", "yes"
    )


def _prepare_search_indexes(driver: Driver) -> None:
    """Create the search indexes the audited renders name and wait for them to be online.

    ``EXPLAIN`` resolves a named search index while planning, so the disposable server needs
    the indexes the suite's SEARCH renders use. The statements are fixed and run only in the
    audit container, never against a shared or user database.
    """
    for statement in _SEARCH_INDEX_SETUP:
        driver.execute_query(statement, database_="neo4j")
    driver.execute_query(_AWAIT_INDEXES, database_="neo4j")


def _image_digest(container: Neo4jContainer) -> str:
    """Return the repository digest of the running image, or its image ID when absent."""
    image = container.get_wrapped_container().image
    digests = image.attrs.get("RepoDigests") or []
    return (str(digests[0]).partition("@")[2] or str(digests[0])) if digests else str(image.id)


def audit_in_container(records: Sequence[RecordedRender]) -> tuple[AuditReport, str, str, str]:
    """
    Start the disposable server, audit the records and close every resource.

    Returns the report and the running version, edition and image digest. The container and
    driver close on every path, including a failed connection and a non-Enterprise server.
    """
    container = new_container()
    with container, container.get_driver(notifications_min_severity="OFF") as driver:
        driver.verify_connectivity()
        result = driver.execute_query(
            """CALL dbms.components() YIELD name, versions, edition
    WHERE name = 'Neo4j Kernel'
    RETURN versions[0] AS version, edition""",
            database_="neo4j",
        )
        if not result.records:
            raise AuditError("Neo4j returned no component entry for the running server.")
        version, edition = str(result.records[0]["version"]), str(result.records[0]["edition"])
        if edition.lower() != "enterprise":
            raise AuditError(f"The audit requires Neo4j Enterprise, but the container reports {edition}.")
        _prepare_search_indexes(driver)
        report = audit_records(records, lambda command, parameters: explain(driver, command, parameters))
        digest = _image_digest(container)
    return report, version, edition, digest


def _print_report(report: AuditReport, version: str, edition: str, digest: str) -> None:
    """Print the image tag, digest, running server and the four outcome counts."""
    click.echo(f"Image: {AUDIT_IMAGE}")
    click.echo(f"Digest: {digest}")
    click.echo(f"Neo4j: {version} ({edition})")
    click.echo(
        f"{report.checked} checks: {report.accepted} accepted, {report.expected_rejections} expected rejections, "
        f"{report.unexpected_rejections} unexpected rejections, {report.unexpected_acceptances} unexpected acceptances."
    )
    for check in report.mismatches:
        click.echo("")
        click.echo(check.describe())


@click.command()
def main() -> None:
    """Audit every rendered statement in a disposable Neo4j Enterprise container."""
    try:
        records = collect_records()
        report, version, edition, digest = audit_in_container(records)
    except AuditError as error:
        raise click.ClickException(str(error)) from error
    except Exception as error:
        raise click.ClickException(f"Audit infrastructure failure: {error}") from error
    _print_report(report, version, edition, digest)
    if report.mismatches:
        raise click.exceptions.Exit(1)


if __name__ == "__main__":
    main()
