"""
Record every statement rendered while a pytest session runs.

Loaded with ``-p tools.record_cypher`` and ``--record-cypher``, the plugin replaces the ``Renderer.get`` factory for
the session. Every renderer it hands out appends a `RecordedRender` for each statement it renders, so the record is
what the suite executes, including renders through `Statement.render` and during collection. ``Renderer.render`` and
the rest of the public surface stay unchanged. Recording ends when the plugin is unconfigured, so a retained renderer
appends nothing. Nothing is written to disk and no driver is imported: `RECORDS` keeps Python parameter values.
"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import AbstractContextManager
from dataclasses import dataclass
from types import TracebackType

import pytest

from cypher_dsl import Configuration, Rendered, Renderer, RenderInput

__all__ = ["RECORDS", "ExpectedRejection", "RecordedRender", "expect_server_reject"]


@dataclass(frozen=True)
class ExpectedRejection:
    """
    A server error one recorded statement is expected to provoke.

    `code` and `reason` are recorded verbatim. Only `code` is compared; the reason is a note for
    the report and is not matched against the server message.
    """

    code: str
    reason: str


@dataclass(frozen=True)
class RecordedRender:
    """
    One statement a recording renderer produced.

    `parameters` is a copy of the render's binding dictionary, `unbound_parameters` names the values still to supply,
    and `source` is the node ID of the test that rendered it or an empty string outside a test.
    """

    cypher: str
    parameters: dict[str, object]
    unbound_parameters: frozenset[str]
    source: str
    expected_rejection: ExpectedRejection | None


RECORDS: list[RecordedRender] = []

_RECORDING = False
_NODE_ID = ""
_EXPECTATION: ExpectedRejection | None = None
_EXPECTATION_RENDERS = 0
_ORIGINAL_GET: classmethod | None = None


class _RecordingRenderer(Renderer):
    """A renderer that appends a record for each render and returns the same `Rendered`."""

    def render(self, query: RenderInput) -> Rendered:
        rendered = super().render(query)
        _record(rendered)
        return rendered


class _ExpectedRejectionScope(AbstractContextManager[None]):
    """Mark the one successful render inside the block as a statement the server is expected to reject."""

    def __init__(self, code: str, reason: str = "") -> None:
        self._expected = ExpectedRejection(code, reason)

    def __enter__(self) -> None:
        global _EXPECTATION, _EXPECTATION_RENDERS
        if not _RECORDING:
            return None
        if _EXPECTATION is not None:
            pytest.fail("expect_server_reject scopes cannot nest. Mark the render in one block only.")
        _EXPECTATION = self._expected
        _EXPECTATION_RENDERS = 0

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool:
        global _EXPECTATION, _EXPECTATION_RENDERS
        if not _RECORDING:
            return False
        renders = _EXPECTATION_RENDERS
        _EXPECTATION = None
        _EXPECTATION_RENDERS = 0
        if exc_type is None and renders == 0:
            pytest.fail("expect_server_reject marked no successful render. Put the marked render inside the block.")
        return False


def expect_server_reject(code: str, reason: str = "") -> AbstractContextManager[None]:
    """
    Mark the one successful render inside the block as a statement the server is expected to reject.

    Outside a recording session the block is inert, so an ordinary test can carry the marker. In a recording session
    the block must render exactly once and cannot nest. An empty block or a second successful render fails the test.

    Args:
        code: The Neo4j status code the server is expected to return. Only this value is compared.
        reason: An optional note for the report, such as why rejection is the point of the case.
    """
    return _ExpectedRejectionScope(code, reason)


def _record(rendered: Rendered) -> None:
    global _EXPECTATION_RENDERS
    if not _RECORDING:
        return
    expectation = None
    if _EXPECTATION is not None:
        if _EXPECTATION_RENDERS:
            pytest.fail(
                f"expect_server_reject marks one render, but {_NODE_ID or 'this block'} rendered again. "
                "Split the block or drop the marker."
            )
        _EXPECTATION_RENDERS = 1
        expectation = _EXPECTATION
    RECORDS.append(
        RecordedRender(
            cypher=rendered.cypher,
            parameters=dict(rendered.parameters),
            unbound_parameters=frozenset(rendered.unbound_parameters),
            source=_NODE_ID,
            expected_rejection=expectation,
        )
    )


def _recording_get(_cls: type[Renderer], configuration: Configuration) -> Renderer:
    return _RecordingRenderer(configuration)


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--record-cypher", action="store_true", default=False, help="Record every render in RECORDS.")


def pytest_configure(config: pytest.Config) -> None:
    global _NODE_ID, _ORIGINAL_GET, _RECORDING
    _NODE_ID = ""
    if not config.getoption("--record-cypher"):
        return
    _ORIGINAL_GET = Renderer.__dict__["get"]
    _RECORDING = True
    Renderer.get = classmethod(_recording_get)


def pytest_unconfigure(config: pytest.Config) -> None:
    global _NODE_ID, _ORIGINAL_GET, _RECORDING
    _RECORDING, _NODE_ID = False, ""
    if _ORIGINAL_GET is not None:
        Renderer.get = _ORIGINAL_GET
        _ORIGINAL_GET = None


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_protocol(item: pytest.Item, nextitem: pytest.Item | None) -> Generator[None, object, object]:
    global _NODE_ID
    if not _RECORDING:
        return (yield)
    _NODE_ID = item.nodeid
    try:
        return (yield)
    finally:
        _NODE_ID = ""
