"""Execute the examples in the user documentation.

Every documented claim is a pair of blocks: Python that builds and prints, followed by the
Cypher it renders or the text it prints. Running each pair here means a documented claim
cannot drift from the library without failing the suite.

A page's blocks run in order in one namespace, because a later example may reuse a name an
earlier one bound. Line breaks and indentation are not compared: a page fits a statement
into 80 columns by breaking it at clause boundaries, while the renderer writes one line and
pretty printing wraps at 120. The words and their order are what the pages claim, so those
are pinned. The placement of a language prefix is the exception: the renderer puts it
inline by default and on its own line under ``pretty_print``, so the page's shown
placement must match what its example renders.

A block that states its own expectations with assertions instead of printing, or that would
open a connection, has no block beneath it and is documentation rather than an example: it
is shown on the page and not executed here. Every block with an output block beneath it runs
without a database. Each page runs under its own parametrised test, so the audit attributes
a documented render to the page that shows it.
"""

from __future__ import annotations

import io
from contextlib import redirect_stdout
from pathlib import Path
from typing import Final

import pytest

DOCS: Final = Path(__file__).resolve().parents[2] / "docs"
PAGES: Final = sorted(DOCS.glob("*.rst"))
LANGUAGE_PREFIXES: Final = ("CYPHER 5", "CYPHER 25")

Block = tuple[str, str]
Example = tuple[str, str]


def _code_blocks(text: str) -> list[Block]:
    """Return the page's code blocks as (kind, body) in document order."""
    lines = text.splitlines()
    blocks: list[Block] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.startswith(".. code-block:: "):
            index += 1
            continue
        kind = line.removeprefix(".. code-block:: ").strip()
        body: list[str] = []
        index += 1
        while index < len(lines) and (not lines[index].strip() or lines[index].startswith("    ")):
            body.append(lines[index][4:] if lines[index].startswith("    ") else "")
            index += 1
        blocks.append((kind, "\n".join(body).strip("\n")))
    return blocks


def _examples(page: Path) -> list[Example]:
    """Return (source, expected output) for every python block that has an output block beneath it."""
    blocks = _code_blocks(page.read_text())
    examples: list[Example] = []
    for position, (kind, body) in enumerate(blocks):
        paired = position + 1 < len(blocks) and blocks[position + 1][0] in {"cypher", "text"}
        if kind == "python" and paired:
            examples.append((body, blocks[position + 1][1]))
    return examples


def _unwrapped(text: str) -> str:
    """Collapse the line breaks and indentation a page uses to fit a block into 80 columns."""
    return " ".join(line.strip() for line in text.splitlines())


def _prefix_layouts(text: str) -> list[tuple[str, str]]:
    """Return each language prefix with the placement the text shows: ``alone`` or ``inline``."""
    layouts: list[tuple[str, str]] = []
    for line in text.splitlines():
        stripped = line.strip()
        for prefix in LANGUAGE_PREFIXES:
            if stripped == prefix:
                layouts.append((prefix, "alone"))
                break
            if stripped.startswith(prefix + " "):
                layouts.append((prefix, "inline"))
                break
    return layouts


def test_the_pages_have_examples():
    """A parser regression that finds no pairs would pass the suite while checking nothing."""
    assert sum(len(_examples(page)) for page in PAGES) >= 100


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.stem)
def test_page_examples_render_what_they_document(page: Path) -> None:
    """Run every example on the page in order and report each pair that disagrees."""
    namespace: dict[str, object] = {"__name__": "__main__"}
    failures: list[str] = []
    for number, (source, expected) in enumerate(_examples(page)):
        output = io.StringIO()
        try:
            with redirect_stdout(output):
                exec(compile(source, f"{page}:block-{number}", "exec"), namespace)
        except Exception as error:
            failures.append(f"block {number} raised {type(error).__name__}: {error}")
            continue
        printed = _unwrapped(output.getvalue())
        if printed != (wanted := _unwrapped(expected)):
            failures.append(f"block {number}\nexpected: {wanted}\nactual:   {printed}")
        elif (shown := _prefix_layouts(expected)) != (rendered := _prefix_layouts(output.getvalue())):
            failures.append(
                f"block {number}: the page shows {shown} but the example renders {rendered}. "
                "A prefix on its own line needs pretty_print=True; an inline prefix needs it removed."
            )
    assert not failures, f"{page.name}\n\n" + "\n\n".join(failures)
