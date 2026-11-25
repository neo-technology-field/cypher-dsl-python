"""Execute the examples in the user documentation.

Every documented claim is a pair of blocks: Python that builds and prints, followed by the
Cypher it renders or the text it prints. Running each pair here means a documented claim
cannot drift from the library without failing the suite.

A page's blocks run in order in one namespace, because a later example may reuse a name an
earlier one bound. Line breaks and indentation are not compared: a page fits a statement
into 80 columns by breaking it at clause boundaries, while the renderer writes one line and
pretty printing wraps at 120. The words and their order are what the pages claim, so those
are pinned.

A block that needs a running server is marked in the page with ``.. docs-test:
needs-server`` above it and is skipped here. A block that states its own expectations with
assertions instead of printing is marked ``.. docs-test: asserts``, and its output is not
compared. Every other block runs without a database.
"""

from __future__ import annotations

import io
from contextlib import redirect_stdout
from pathlib import Path
from typing import Final

import pytest

DOCS: Final = Path(__file__).resolve().parents[2] / "docs"
PAGES: Final = sorted(DOCS.glob("*.rst"))
MARKER: Final = ".. docs-test: "
NEEDS_SERVER: Final = "needs-server"
ASSERTS: Final = "asserts"

Block = tuple[str, str, str | None]
Example = tuple[str, str | None, str | None]


def _code_blocks(text: str) -> list[Block]:
    """Return the page's code blocks as (kind, body, marker) in document order."""
    lines = text.splitlines()
    blocks: list[Block] = []
    marker: str | None = None
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.strip().startswith(MARKER):
            marker = line.strip().removeprefix(MARKER)
        if not line.startswith(".. code-block:: "):
            index += 1
            continue
        kind = line.removeprefix(".. code-block:: ").strip()
        body: list[str] = []
        index += 1
        while index < len(lines) and (not lines[index].strip() or lines[index].startswith("    ")):
            body.append(lines[index][4:] if lines[index].startswith("    ") else "")
            index += 1
        blocks.append((kind, "\n".join(body).strip("\n"), marker))
        marker = None
    return blocks


def _examples(page: Path) -> list[Example]:
    """Return (source, expected output, marker) for every python block on the page."""
    blocks = _code_blocks(page.read_text())
    examples: list[Example] = []
    for position, (kind, body, marker) in enumerate(blocks):
        if kind != "python":
            continue
        paired = position + 1 < len(blocks) and blocks[position + 1][0] in {"cypher", "text"}
        if not paired and marker is None:
            raise AssertionError(
                f"{page.name}: the python block at position {position} has no following cypher or text block, "
                f"and no {MARKER} marker."
            )
        examples.append((body, blocks[position + 1][1] if paired else None, marker))
    return examples


def _unwrapped(text: str) -> str:
    """Collapse the line breaks and indentation a page uses to fit a block into 80 columns."""
    return " ".join(line.strip() for line in text.splitlines())


def test_the_pages_have_examples():
    """A parser regression that finds no pairs would pass the suite while checking nothing."""
    assert sum(len(_examples(page)) for page in PAGES) >= 100


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.stem)
def test_page_examples_render_what_they_document(page: Path) -> None:
    """Run every example on the page in order and report each pair that disagrees."""
    namespace: dict[str, object] = {"__name__": "__main__"}
    failures: list[str] = []
    for number, (source, expected, marker) in enumerate(_examples(page)):
        if marker == NEEDS_SERVER:
            continue
        output = io.StringIO()
        try:
            with redirect_stdout(output):
                exec(compile(source, f"{page}:block-{number}", "exec"), namespace)
        except Exception as error:
            failures.append(f"block {number} raised {type(error).__name__}: {error}")
            continue
        printed = _unwrapped(output.getvalue())
        if expected is not None and printed != (wanted := _unwrapped(expected)):
            failures.append(f"block {number}\nexpected: {wanted}\nactual:   {printed}")
    assert not failures, f"{page.name}\n\n" + "\n\n".join(failures)
