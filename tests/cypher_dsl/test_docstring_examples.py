"""
Pin the executable examples in the public function docstrings.

Every public function exported from the package facade carries a doctest that shows a
working call. ``help(cypher_dsl.match)`` therefore returns the rule and an example that
runs. This module discovers those functions instead of listing them, so a new export
without a parsed example fails here rather than reaching a reader as an empty entry.

The suite is offline. It parses and runs the docstrings itself and needs no documentation
dependencies.
"""

from __future__ import annotations

import doctest
import inspect
import io
from typing import Final

import pytest

import cypher_dsl

FUNCTION_EXPORTS: Final = tuple(name for name in cypher_dsl.__all__ if inspect.isfunction(getattr(cypher_dsl, name)))


def _check_docstring(export_name: str, docstring: str) -> None:
    """Run every parsed example in one docstring and report the symbol on a mismatch.

    The doctest location omits a line number, because a cleaned docstring has no reliable
    source line. The symbol and the runner output carry what a reader needs.
    """
    examples = doctest.DocTestParser().get_examples(docstring)
    assert examples, f"{export_name} has no parsed doctest example"
    test = doctest.DocTest(examples, {}, export_name, "<docstring>", None, docstring)
    output = io.StringIO()
    result = doctest.DocTestRunner().run(test, out=output.write)
    skips = getattr(result, "skipped", 0)
    assert result.attempted == len(examples) and skips == 0, (
        f"{export_name} docstring: parsed {len(examples)} examples, attempted {result.attempted}; "
        f"a skipped prompt is not enforced\n{output.getvalue()}"
    )
    assert result.failed == 0, (
        f"{export_name} docstring example failed: {result.failed} of {result.attempted}\n{output.getvalue()}"
    )


def _check_example(export_name: str) -> None:
    """Run one exported function's doctest."""
    _check_docstring(export_name, inspect.getdoc(getattr(cypher_dsl, export_name)) or "")


def test_the_facade_exports_public_functions() -> None:
    """Discovery finds function builders, so the parametrised cases are not vacuous."""
    assert FUNCTION_EXPORTS


def test_a_fully_skipped_example_is_rejected() -> None:
    """A prompt marked SKIP never runs, so it cannot satisfy the gate."""
    docstring = """
    >>> 1 + 1  # doctest: +SKIP
    3
    """
    with pytest.raises(AssertionError, match="a skipped prompt is not enforced"):
        _check_docstring("skipped_example", docstring)


def test_a_skipped_result_after_a_setup_prompt_is_rejected() -> None:
    """A setup prompt that runs does not hide a skipped result with wrong output."""
    docstring = """
    >>> value = 1
    >>> value + 1  # doctest: +SKIP
    99
    """
    with pytest.raises(AssertionError, match="a skipped prompt is not enforced"):
        _check_docstring("partly_skipped_example", docstring)


@pytest.mark.parametrize("export_name", FUNCTION_EXPORTS)
def test_every_public_function_docstring_example_executes(export_name: str) -> None:
    """Each public function's doctest runs in its own globals and matches its output."""
    _check_example(export_name)
