"""
Regression tests for the opt-in recorder in ``tools/record_cypher.py``.
Every case runs a nested pytest session in a subprocess, so this suite's renderer is never patched.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# The bridge carries the pre-session ``Renderer.render`` into the child, which proves it was never replaced.
DRIVER = """
import sys
import types

import pytest

from cypher_dsl import Configuration, Renderer, match, node

import tools.record_cypher as recorder

bridge = types.ModuleType("record_cypher_bridge")
bridge.ORIGINAL_RENDER = Renderer.__dict__["render"]
bridge.RETAINED = []
sys.modules["record_cypher_bridge"] = bridge

original_get = Renderer.__dict__["get"]
exit_code = pytest.main(
    ["-q", "--no-header", "-p", "no:cacheprovider", "--record-cypher", sys.argv[1] + "/" + sys.argv[2]],
    plugins=[recorder],
)
assert exit_code == 0, f"the recording session failed with exit code {exit_code}"
assert Renderer.__dict__["render"] is bridge.ORIGINAL_RENDER, "Renderer.render changed during the session"
assert Renderer.__dict__["get"] is original_get, "Renderer.get was not restored after the session"
assert bridge.RETAINED, "the session retained no recording renderer"
person = node("Person", name="p")
before = len(recorder.RECORDS)
bridge.RETAINED[0].render(match(person).returning(person["name"]))
assert len(recorder.RECORDS) == before, "a retained renderer recorded after the plugin was unconfigured"
assert type(Renderer.get(Configuration(server_version="5.26"))) is Renderer, "the factory still records"
raise SystemExit(0)
"""

PLAIN_DRIVER = """
import sys

import pytest

raise SystemExit(pytest.main(["-q", "--no-header", "-p", "no:cacheprovider", sys.argv[1] + "/" + sys.argv[2]]))
"""

LIFECYCLE_DRIVER = """
import sys

import pytest

import tools.record_cypher as recorder


def run(name, recording):
    args = ["-q", "--no-header", "-p", "no:cacheprovider", sys.argv[1] + "/" + name]
    if recording:
        args.append("--record-cypher")
    return pytest.main(args, plugins=[recorder])


def sources(start):
    return [record.source for record in recorder.RECORDS[start:]]


first = len(recorder.RECORDS)
assert run("lifecycle_first.py", True) == 0
assert sources(first) == ["lifecycle_first.py::test_previous"] * 3 + [""], sources(first)
middle = len(recorder.RECORDS)
assert run("lifecycle_first.py", False) == 0
assert len(recorder.RECORDS) == middle, "a recording-disabled session recorded"
final = len(recorder.RECORDS)
assert run("lifecycle_second.py::test_phases", True) == 0
phases = "lifecycle_second.py::test_phases"
assert sources(final) == ["", *[phases] * 5, ""], sources(final)
failed = len(recorder.RECORDS)
assert run("lifecycle_second.py::test_failing_finaliser", True) == 1
assert sources(failed)[-2:] == ["lifecycle_second.py::test_failing_finaliser", ""], sources(failed)
raise SystemExit(0)
"""

RECORDING_SESSION = """
from typing import get_type_hints

import record_cypher_bridge as bridge
from cypher_dsl import Configuration, RenderInput, Renderer, match, node, param, raw
from tools.record_cypher import RECORDS, ExpectedRejection, expect_server_reject

PERSON = node("Person", name="p")
CONFIGURATION = Configuration(server_version="5.26")
COLLECTED = Renderer.get(CONFIGURATION)
PARAMETERISED = (
    match(PERSON)
    .where(PERSON["rating"] > param("min_rating", 3))
    .where(PERSON["name"] == param("name"))
    .returning(PERSON)
    .build()
)
COLLECTED.render(PARAMETERISED)
bridge.RETAINED.append(COLLECTED)
COLLECTED_CYPHER = "MATCH (p:Person) WHERE p.rating > $min_rating AND p.`name` = $name RETURN p"
NODE = "recording_session.py::test_a_renderer_obtained_before_the_test_records_its_later_render"


def test_the_collection_render_has_no_node_id():
    assert [(record.source, record.cypher) for record in RECORDS[:1]] == [("", COLLECTED_CYPHER)]


def test_render_and_its_annotations_are_unchanged():
    assert Renderer.__dict__["render"] is bridge.ORIGINAL_RENDER
    assert get_type_hints(Renderer.render)["query"] == RenderInput


def test_a_renderer_obtained_before_the_test_records_its_later_render():
    before = len(RECORDS)
    rendered = COLLECTED.render(PARAMETERISED)
    assert [record.source for record in RECORDS[before:]] == [NODE]
    record = RECORDS[before]
    assert record.parameters == {"min_rating": 3}
    assert record.parameters is not rendered.parameters
    assert record.unbound_parameters == frozenset({"name"})


def test_statement_render_is_recorded():
    statement = match(PERSON).returning(PERSON["name"]).build()
    before = len(RECORDS)
    statement.render(CONFIGURATION)
    assert [record.cypher for record in RECORDS[before:]] == ["MATCH (p:Person) RETURN p.`name`"]
    assert RECORDS[before].source == "recording_session.py::test_statement_render_is_recorded"


def test_a_mixed_expectation_marks_only_the_intended_render():
    renderer = Renderer.get(CONFIGURATION)
    accepted = match(PERSON).returning(PERSON["name"]).build()
    rejected = match(PERSON).returning(raw("unknownFunction()")).build()
    before = len(RECORDS)
    renderer.render(accepted)
    with expect_server_reject("Neo.ClientError.Statement.SyntaxError", "unknown function"):
        renderer.render(rejected)
    renderer.render(accepted)
    records = RECORDS[before:]
    assert [record.expected_rejection for record in records] == [
        None,
        ExpectedRejection("Neo.ClientError.Statement.SyntaxError", "unknown function"),
        None,
    ]
    assert records[1].cypher == "MATCH (p:Person) RETURN unknownFunction()"
"""

LIFECYCLE_FIRST = """
from cypher_dsl import Configuration, Renderer, lit, returning

RENDERER = Renderer.get(Configuration(server_version="5.26"))


def test_previous():
    RENDERER.render(returning(lit("body")))
"""

LIFECYCLE_SECOND = """
import pytest

from cypher_dsl import Configuration, Renderer, match, node

PERSON = node("Person", name="p")
RENDERER = Renderer.get(Configuration(server_version="5.26"))
RENDERER.render(match(PERSON).returning(PERSON["name"]))


@pytest.fixture
def a_render_in_each_phase():
    RENDERER.render(match(PERSON).returning(PERSON["name"]))
    yield
    RENDERER.render(match(PERSON).returning(PERSON["name"]))


def test_phases(a_render_in_each_phase):
    RENDERER.render(match(PERSON).returning(PERSON["name"]))


@pytest.fixture
def a_failing_finaliser():
    yield
    RENDERER.render(match(PERSON).returning(PERSON["name"]))
    raise RuntimeError("finaliser failed")


def test_failing_finaliser(a_failing_finaliser):
    RENDERER.render(match(PERSON).returning(PERSON["name"]))
"""

LIFECYCLE_CONFTEST = """
import pytest

from cypher_dsl import Configuration, Renderer, lit, returning


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_setup(item):
    Renderer.get(Configuration(server_version="5.26")).render(returning(lit("setup-wrapper")))
    yield


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_teardown(item, nextitem):
    yield
    Renderer.get(Configuration(server_version="5.26")).render(returning(lit("teardown-wrapper")))


def pytest_sessionfinish(session, exitstatus):
    Renderer.get(Configuration(server_version="5.26")).render(returning(lit("session-finish")))
"""

FAILING_SCOPES_SESSION = """
import pytest

import record_cypher_bridge as bridge
from cypher_dsl import Configuration, Renderer, match, node
from tools.record_cypher import expect_server_reject

PERSON = node("Person", name="p")
EXPECTED = ("Neo.ClientError.Statement.SyntaxError", "unknown function")
bridge.RETAINED.append(Renderer.get(Configuration(server_version="5.26")))


def test_an_empty_expectation_scope_fails():
    with pytest.raises(pytest.fail.Exception, match="marked no"):
        with expect_server_reject(*EXPECTED):
            pass


def test_two_renders_in_one_expectation_scope_fail():
    renderer = Renderer.get(Configuration(server_version="5.26"))
    with pytest.raises(pytest.fail.Exception, match="marks one render"):
        with expect_server_reject(*EXPECTED):
            renderer.render(match(PERSON).returning(PERSON["name"]).build())
            renderer.render(match(PERSON).returning(PERSON["name"]).build())
"""

PLAIN_SESSION = """
from cypher_dsl import Configuration, Renderer, match, node
from tools.record_cypher import expect_server_reject

PERSON = node("Person", name="p")
EXPECTED = ("Neo.ClientError.Statement.SyntaxError", "unknown function")


def test_the_marker_is_inert_without_the_plugin():
    renderer = Renderer.get(Configuration(server_version="5.26"))
    with expect_server_reject(*EXPECTED):
        renderer.render(match(PERSON).returning(PERSON["name"]))
        renderer.render(match(PERSON).returning(PERSON["name"]))
    with expect_server_reject(*EXPECTED):
        pass
"""


def run_session(tmp_path: Path, driver: str, files: dict[str, str]) -> None:
    """Run one driver in a subprocess and fail the outer test when it reports a failure."""
    for name, source in files.items():
        (tmp_path / name).write_text(source, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-c", driver, str(tmp_path), *files],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, f"the inner session did not pass\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"


@pytest.mark.parametrize(
    ("driver", "files"),
    [
        (DRIVER, {"recording_session.py": RECORDING_SESSION}),
        (
            LIFECYCLE_DRIVER,
            {
                "conftest.py": LIFECYCLE_CONFTEST,
                "lifecycle_first.py": LIFECYCLE_FIRST,
                "lifecycle_second.py": LIFECYCLE_SECOND,
            },
        ),
        (DRIVER, {"failing_scopes.py": FAILING_SCOPES_SESSION}),
        (PLAIN_DRIVER, {"plain_session.py": PLAIN_SESSION}),
    ],
    ids=["recording", "lifecycle", "scopes", "plain"],
)
def test_nested_sessions(tmp_path: Path, driver: str, files: dict[str, str]) -> None:
    run_session(tmp_path, driver, files)
