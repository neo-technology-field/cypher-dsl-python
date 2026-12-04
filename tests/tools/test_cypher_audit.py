"""Offline regression tests for the manual Cypher audit in ``tools/check_cypher.py``."""

from __future__ import annotations

import sys
import types
from types import SimpleNamespace

import pytest
from click.testing import CliRunner

import tools.record_cypher as recorder
from tools import check_cypher
from tools.record_cypher import ExpectedRejection, RecordedRender

SYNTAX, MISSING = "Neo.ClientError.Statement.SyntaxError", "Neo.ClientError.Procedure.ProcedureNotFound"
PREFIXED = "CYPHER 25 RETURN $kept, $missing"


@pytest.fixture(autouse=True)
def isolated_records(monkeypatch: pytest.MonkeyPatch) -> list[RecordedRender]:
    """Keep the tests away from the recorder list of an enclosing audit session."""
    records: list[RecordedRender] = []
    monkeypatch.setattr(recorder, "RECORDS", records)
    return records


def record(cypher, parameters=None, unbound=frozenset(), source="tests/test_example.py", expected=None):
    return RecordedRender(cypher, {} if parameters is None else dict(parameters), unbound, source, expected)


def test_explain_prepends_and_grouping_uses_sorted_bindings() -> None:
    calls = []
    report = check_cypher.audit_records(
        [
            record(PREFIXED, {"kept": 1, "marker": 2}, frozenset({"kept", "missing"}), source="first"),
            record(PREFIXED, {"marker": 2, "kept": 1}, frozenset({"missing"}), source="second"),
            record("RETURN $v", {"v": 1}, source="int"),
            record("RETURN $v", {"v": True}, source="bool"),
        ],
        lambda command, bindings: calls.append((command, dict(bindings))),
    )
    assert calls[0] == (f"EXPLAIN {PREFIXED}", {"kept": 1, "marker": 2, "missing": None})
    assert [type(item[1]["v"]) for item in calls[1:]] == [int, bool]
    assert (report.checked, report.sources) == (3, ("first", "second", "int", "bool"))


@pytest.mark.parametrize(
    "records",
    [
        [
            record("RETURN 1", source="accepted"),
            record("RETURN 1", source="rejected", expected=ExpectedRejection(SYNTAX, "x")),
        ],
        [
            record("RETURN 1", source="syntax", expected=ExpectedRejection(SYNTAX, "x")),
            record("RETURN 1", source="missing", expected=ExpectedRejection(MISSING, "y")),
        ],
    ],
)
def test_contradictory_expectations_fail_before_the_adapter(records: list[RecordedRender]) -> None:
    with pytest.raises(check_cypher.ContradictoryExpectation):
        check_cypher.audit_records(records, lambda command, bindings: pytest.fail("adapter called"))


def test_outcomes_are_classified_and_mismatches_keep_every_source() -> None:
    rejections = {
        "EXPLAIN RETURN wrong()": (SYNTAX, "Unknown function 'wrong'"),
        "EXPLAIN RETURN $p": ("Neo.ClientError.Statement.ParameterMissing", "Expected parameter p"),
        "EXPLAIN RETURN elementId(n)": (SYNTAX, "Variable `n` not defined"),
    }

    def explain(command, bindings):
        return check_cypher.StatementRejection(*rejections[command]) if command in rejections else None

    report = check_cypher.audit_records(
        [
            record("RETURN 1", source="accepted"),
            record("RETURN wrong()", source="matching", expected=ExpectedRejection(SYNTAX, "unknown function")),
            record("RETURN $p", {"p": 1}, source="wrong code", expected=ExpectedRejection(SYNTAX, "syntax")),
            record("RETURN $p", {"p": 1}, source="wrong code 2", expected=ExpectedRejection(SYNTAX, "another reason")),
            record("RETURN elementId(n)", source="unmarked"),
            record("RETURN elementId(n)", source=""),
            record("RETURN 2", source="unexpectedly valid", expected=ExpectedRejection(SYNTAX, "deliberate")),
        ],
        explain,
    )
    assert (report.checked, report.accepted, report.expected_rejections) == (5, 1, 1)
    assert (report.unexpected_rejections, report.unexpected_acceptances) == (2, 1)
    descriptions = "\n".join(check.describe() for check in report.mismatches)
    for text in (
        "RETURN $p",
        "ParameterMissing",
        "wrong code: syntax",
        "wrong code 2: another reason",
        "not defined",
        "unmarked",
        "(no owning test)",
        "RETURN 2",
        "deliberate",
    ):
        assert text in descriptions


def test_collection_runs_the_offline_suite_with_the_recorder(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def fake_main(arguments, plugins):
        calls.append((arguments, plugins))
        recorder.RECORDS.append(record("RETURN 1"))
        return pytest.ExitCode.OK

    monkeypatch.setattr(check_cypher.pytest, "main", fake_main)
    collected = check_cypher.collect_records(["tests/cypher_dsl/test_example.py"])
    assert [item.cypher for item in collected] == ["RETURN 1"]
    assert calls[0][1] == [recorder]
    assert "--record-cypher" in calls[0][0]
    assert "tests/cypher_dsl/test_example.py" in calls[0][0]
    assert "tools.record_cypher" not in calls[0][0]


def test_collection_excludes_the_manual_examples_from_the_default_selection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []

    def fake_main(arguments, plugins):
        calls.append(arguments)
        recorder.RECORDS.append(record("RETURN 1"))
        return pytest.ExitCode.OK

    monkeypatch.setattr(check_cypher.pytest, "main", fake_main)
    check_cypher.collect_records()
    assert "tests/cypher_dsl" in calls[0]
    assert "--ignore=tests/cypher_dsl/test_manual_examples.py" in calls[0]


@pytest.mark.parametrize(
    ("exit_code", "message"),
    [(pytest.ExitCode.OK, "no statements"), (pytest.ExitCode.TESTS_FAILED, "did not pass")],
)
def test_an_empty_or_failing_collection_aborts(monkeypatch: pytest.MonkeyPatch, exit_code, message: str) -> None:
    monkeypatch.setattr(check_cypher.pytest, "main", lambda *args, **kwargs: exit_code)
    with pytest.raises(check_cypher.AuditError, match=message):
        check_cypher.collect_records(["tests/cypher_dsl/test_example.py"])


def test_the_container_uses_the_image_username_and_an_ephemeral_password(monkeypatch) -> None:
    created = []

    class FakeContainer:
        def __init__(self, image, username=None, password=None):
            created.append((image, username, password))
            self.environment = {}

        def with_env(self, name, value):
            self.environment[name] = value
            return self

    module = types.ModuleType("testcontainers.community.neo4j")
    module.Neo4jContainer = FakeContainer
    monkeypatch.setitem(sys.modules, "testcontainers.community.neo4j", module)
    first = check_cypher.new_container()
    second = check_cypher.new_container()
    assert [(image, username) for image, username, _ in created] == [("neo4j:enterprise", "neo4j")] * 2
    assert created[0][2] and created[0][2] != created[1][2]
    assert [item.environment for item in (first, second)] == [{"NEO4J_ACCEPT_LICENSE_AGREEMENT": "yes"}] * 2


class _Closeable:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.closed = True


class _FakeDriver(_Closeable):
    def __init__(self, version="2026.11.0", edition="enterprise", error=None, plan=True):
        self.version, self.edition, self.error, self.plan = version, edition, error, plan
        self.calls, self.queries, self.closed = [], [], False

    def verify_connectivity(self):
        self.calls.append("verify_connectivity")
        if self.error:
            raise self.error

    def execute_query(self, command, parameters_=None, database_=None):
        if self.error:
            raise self.error
        self.calls.append(command)
        self.queries.append((command, parameters_, database_))
        records = [{"version": self.version, "edition": self.edition}] if "dbms.components" in command else []
        return SimpleNamespace(records=records, summary=SimpleNamespace(plan=self.plan))


class _FakeContainer(_Closeable):
    def __init__(self, driver, digest="neo4j@sha256:abc", image_id="sha256:image-id"):
        image = SimpleNamespace(attrs={"RepoDigests": [digest] if digest else []}, id=image_id)
        self.driver, self.wrapped, self.closed = driver, SimpleNamespace(image=image), False

    def get_driver(self, **kwargs):
        self.driver_kwargs = kwargs
        return self.driver

    def get_wrapped_container(self):
        return self.wrapped


@pytest.mark.parametrize(
    ("kwargs", "exception", "match"),
    [
        ({}, None, ""),
        ({"error": OSError("connection refused")}, OSError, "connection refused"),
        ({"edition": "community"}, check_cypher.AuditError, "Enterprise"),
    ],
)
def test_the_audit_closes_on_every_path(monkeypatch, kwargs, exception, match) -> None:
    driver = _FakeDriver(**kwargs)
    container = _FakeContainer(driver)
    monkeypatch.setattr(check_cypher, "new_container", lambda: container)
    monkeypatch.setattr(check_cypher, "explain", lambda driver, command, parameters: None)
    if exception is not None:
        with pytest.raises(exception, match=match):
            check_cypher.audit_in_container([record("RETURN 1")])
    else:
        report, version, edition, digest = check_cypher.audit_in_container([record("RETURN 1")])
        assert report.accepted == 1
        assert (version, edition, digest) == ("2026.11.0", "enterprise", "sha256:abc")
        assert container.driver_kwargs == {"notifications_min_severity": "OFF"}
        assert driver.calls[0] == "verify_connectivity"
        assert driver.calls[1].startswith("CALL dbms.components")
        assert check_cypher._image_digest(_FakeContainer(driver, digest="")) == "sha256:image-id"
    assert driver.closed and container.closed


def test_the_audit_prepares_the_search_indexes_before_explaining(monkeypatch) -> None:
    driver = _FakeDriver()
    container = _FakeContainer(driver)
    monkeypatch.setattr(check_cypher, "new_container", lambda: container)
    monkeypatch.setattr(check_cypher, "explain", lambda driver, command, parameters: driver.calls.append(command))

    check_cypher.audit_in_container([record("RETURN 1")])

    commands = driver.calls
    for index_name in ("moviePlots", "reviewEmbeddings", "namesAndTeams", "communications"):
        assert any(index_name in command and command.startswith("CREATE ") for command in commands)
    awaited = commands.index("CALL db.awaitIndexes()")
    explained = next(position for position, command in enumerate(commands) if command.startswith("EXPLAIN "))
    assert commands[1].startswith("CALL dbms.components")
    assert awaited < explained


@pytest.fixture
def neo4j(monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    """Install the Neo4j exception hierarchy the live adapter imports lazily."""
    module = types.ModuleType("neo4j.exceptions")

    class Neo4jError(Exception):
        def __init__(self, code, message):
            super().__init__(message)
            self.code, self.message = code, message

    module.Neo4jError = Neo4jError
    module.DriverError = type("DriverError", (Neo4jError,), {"__str__": lambda self: self.code})
    monkeypatch.setitem(sys.modules, "neo4j.exceptions", module)
    return module


@pytest.mark.parametrize(
    ("error_name", "code", "rejection"),
    [
        ("Neo4jError", "Neo.ClientError.Statement.SyntaxError", True),
        ("Neo4jError", "Neo.ClientError.Procedure.ProcedureNotFound", True),
        ("Neo4jError", "Neo.ClientError.Security.Unauthorized", False),
        ("DriverError", "connection refused", False),
    ],
)
def test_explain_classifies(neo4j, error_name, code, rejection) -> None:
    error = getattr(neo4j, error_name)(code, "diagnostic")
    driver = _FakeDriver(error=error, plan=None) if error_name == "DriverError" else _FakeDriver(error=error)
    if rejection:
        assert check_cypher.explain(driver, "EXPLAIN", {}) == check_cypher.StatementRejection(code, "diagnostic")
    else:
        with pytest.raises(check_cypher.AuditError, match=code):
            check_cypher.explain(driver, "EXPLAIN", {})


@pytest.mark.parametrize("error", [ValueError("cannot pack"), OverflowError("out of range")])
def test_explain_wraps_non_status_failures(neo4j: types.ModuleType, error: Exception) -> None:
    with pytest.raises(check_cypher.AuditError, match="EXPLAIN RETURN 1") as raised:
        check_cypher.explain(_FakeDriver(error=error), "EXPLAIN RETURN 1", {})
    assert raised.value.__cause__ is error


def test_explain_requires_a_plan_and_forwards_exactly(neo4j: types.ModuleType) -> None:
    driver = _FakeDriver(plan=None)
    parameters = {"p": object()}
    with pytest.raises(check_cypher.AuditError, match="no plan"):
        check_cypher.explain(driver, "EXPLAIN RETURN $p", parameters)
    assert driver.queries == [("EXPLAIN RETURN $p", parameters, "neo4j")]
    assert driver.queries[0][1] is parameters


def test_the_report_prints_tag_version_edition_digest_and_counts(capsys) -> None:
    report = check_cypher.audit_records([record("RETURN 1")], lambda command, bindings: None)
    check_cypher._print_report(report, "2026.11.0", "enterprise", "sha256:abc")
    output = capsys.readouterr().out
    assert check_cypher.main.params == []
    for text in ("neo4j:enterprise", "sha256:abc", "2026.11.0", "enterprise", "1 accepted", "0 unexpected"):
        assert text in output


def test_main_exits_non_zero_for_a_mismatch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(check_cypher, "collect_records", lambda: [record("RETURN 1")])
    report = check_cypher.audit_records(
        [record("RETURN 1")], lambda command, bindings: check_cypher.StatementRejection(SYNTAX, "invalid")
    )
    monkeypatch.setattr(check_cypher, "audit_in_container", lambda _: (report, "2026.11.0", "enterprise", "sha256"))
    result = CliRunner().invoke(check_cypher.main, [])
    assert result.exit_code == 1 and "unexpected rejection" in result.output and "RETURN 1" in result.output


def test_main_reports_an_infrastructure_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(check_cypher, "collect_records", lambda: [record("RETURN 1")])

    def fail(records):
        raise OSError("connection refused")

    monkeypatch.setattr(check_cypher, "audit_in_container", fail)
    result = CliRunner().invoke(check_cypher.main, [])
    assert result.exit_code != 0 and "connection refused" in result.output
