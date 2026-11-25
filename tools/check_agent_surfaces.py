"""
Check the agent-readable surfaces of a staged documentation build.

The build writes a Markdown page for every published document, plus ``llms.txt`` and
``llms-full.txt``. It also records the ordered document names in the doctree directory as
build bookkeeping. This tool reads that staged output and reports a missing or unexpected
page, a wrong index order, a broken link, a missing anchor or a wrong index description. It
writes nothing: installing the checked site is the build tool's decision, not this tool's.

Run it against the staging directory, never the live site:

    uv run --group docs python -m tools.check_agent_surfaces --output <staging>

The tool exits non-zero when it finds a problem. The page inventory comes from the build and
the export inventory comes from ``cypher_dsl.__all__``, so adding a page or an export
extends the checks without an edit here.
"""

from __future__ import annotations

import sys
import tomllib
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

import click
from markdown_it import MarkdownIt
from markdown_it.token import Token

import cypher_dsl

PROJECT_ROOT = Path(__file__).resolve().parent.parent
INVENTORY_FILENAME = "published_documents.txt"
PAGE_SUFFIX = ".md"
FULL_PAGE = "llms-full.txt"


@dataclass(frozen=True)
class Report:
    """The counts and problems a check of one output directory found."""

    documents: tuple[str, ...]
    pages: int
    links: int
    exports: int
    problems: tuple[str, ...]


@dataclass(frozen=True)
class _UrlTarget:
    """A normalised URL path and whether the URL names a directory."""

    path: Path
    directory: bool


@dataclass(frozen=True)
class _Index:
    """The parsed agent index: link destinations in order and its column-zero quote lines."""

    destinations: tuple[str, ...]
    quote_lines: tuple[str, ...]


class _AnchorScan(HTMLParser):
    """Collect ``a`` element ids from HTML fragments, in source order."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.anchors: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        for name, value in attrs:
            if name == "id" and value:
                self.anchors.add(value)


def _scan_anchors(fragments: Iterable[str]) -> set[str]:
    """Parse HTML fragments into the anchor ids they define."""
    scan = _AnchorScan()
    for fragment in fragments:
        scan.feed(fragment)
    return scan.anchors


def _html_fragments(tokens: Iterable[Token]) -> Iterator[str]:
    """Yield the raw HTML carried by the tokens, excluding fenced and inline code."""
    return (token.content for token in _walk(tokens) if token.type in {"html_block", "html_inline"})


def _markdown_pages(output: Path) -> list[Path]:
    """Return every Markdown file under the output directory, relative to it."""
    return sorted(path.relative_to(output) for path in output.rglob(f"*{PAGE_SUFFIX}"))


def _tokens(text: str) -> list[Token]:
    """Return the Markdown tokens for one document, with raw HTML enabled."""
    return MarkdownIt("commonmark", {"html": True}).parse(text)


def _walk(tokens: Iterable[Token]) -> Iterator[Token]:
    """Yield tokens and their inline children in document order."""
    for token in tokens:
        yield token
        if token.children:
            yield from _walk(token.children)


def _destinations_from(tokens: Iterable[Token]) -> list[str]:
    """Return the destinations of rendered Markdown links in document order.

    Only a ``link_open`` that the Markdown renderer turns into an anchor counts.
    ``markdown-it-py`` parses an image's alt description as inline children, so link syntax
    there produces a ``link_open`` token that renders nothing; image children are not
    walked. A link wrapping an image is a ``link_open`` beside the image token and stays
    checked. Raw HTML is not a Markdown link and is not collected: source raw HTML is
    rejected by the Sphinx build.
    """
    destinations: list[str] = []
    for token in tokens:
        if token.type == "link_open":
            destinations.append(token.attrs["href"])
        if token.type != "image" and token.children:
            destinations.extend(_destinations_from(token.children))
    return destinations


def _destinations(text: str) -> list[str]:
    """Return the link destinations of one document, in document order."""
    return _destinations_from(_tokens(text))


def _anchors(path: Path) -> set[str]:
    """Return the anchors a Markdown or HTML file actually defines."""
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".html":
        return _scan_anchors([text])
    return _scan_anchors(_html_fragments(_tokens(text)))


def _output_relative(source: Path, output: Path, decoded: str) -> _UrlTarget | None:
    """Return the output-relative target of a decoded URL path, or ``None`` when it leaves.

    Normalisation happens in URL space, before any filesystem lookup. A path that ends in a
    slash or in a ``.`` or ``..`` segment names a directory, and that fact survives
    normalisation: without it, ``guide.md/`` would be checked as the file ``guide.md``. An
    empty path names the source document itself. The caller decodes the URL once and rejects
    a leading slash before this point.
    """
    if not decoded:
        return _UrlTarget(source.relative_to(output), False)
    parts = list(source.parent.relative_to(output).parts)
    segments = decoded.split("/")
    directory = decoded.endswith("/")
    for position, segment in enumerate(segments):
        last = position == len(segments) - 1
        if segment in ("", "."):
            directory = directory or last
            continue
        if segment == "..":
            if not parts:
                return None
            parts.pop()
            directory = directory or last
            continue
        parts.append(segment)
    return _UrlTarget(Path(*parts), directory)


def _exact_entry(output: Path, relative: Path) -> tuple[Path | None, bool]:
    """Return the target of an exact directory-entry walk and whether it escapes the output.

    Each component is looked up by its exact name in the directory entries, so a served name
    is matched without the host filesystem's case folding. A symlink is followed only when
    its target stays in the output, so an in-tree alias is served and an escape is reported.
    """
    current = output
    parts = relative.parts
    for position, part in enumerate(parts):
        if not current.is_dir():
            return None, False
        entry = {candidate.name: candidate for candidate in current.iterdir()}.get(part)
        if entry is None:
            return None, False
        last = position == len(parts) - 1
        if entry.is_symlink():
            resolved = entry.resolve()
            if not resolved.is_relative_to(output):
                return None, True
            if last:
                return resolved, False
            if not resolved.is_dir():
                return None, False
            current = resolved
        elif last:
            return entry, False
        elif entry.is_dir():
            current = entry
        else:
            return None, False
    return None, False


def _check_destinations(
    destinations: Iterable[str], source: Path, output: Path, anchors: dict[Path, set[str]]
) -> tuple[list[str], int]:
    """Return a problem for every internal destination that does not resolve, and its count.

    A root-relative destination is rejected because this site is served under a project
    prefix, so no root-relative URL points at a served page. A destination with a scheme or
    an authority is external and skipped. A directory URL never names a file, because this
    gate accepts only files. Parsed anchors are cached per served file, so two fragments of
    one target parse it once.
    """
    problems: list[str] = []
    checked = 0
    source_name = source.relative_to(output)
    for destination in destinations:
        if not destination:
            continue
        parts = urlsplit(destination)
        if parts.scheme or parts.netloc:
            continue
        checked += 1
        decoded = unquote(parts.path)
        if decoded.startswith("/"):
            problems.append(f"{source_name}: root-relative link is not served by this site: {destination}")
            continue
        target = _output_relative(source, output, decoded)
        if target is None:
            problems.append(f"{source_name}: link target escapes the output directory: {destination}")
            continue
        served, escaped = _exact_entry(output, target.path)
        if escaped:
            problems.append(f"{source_name}: link target escapes the output directory: {destination}")
            continue
        if target.directory or served is None or not served.is_file():
            problems.append(f"{source_name}: missing link target {destination}")
            continue
        fragment = unquote(parts.fragment)
        if fragment:
            if served not in anchors:
                anchors[served] = _anchors(served)
            if fragment not in anchors[served]:
                problems.append(f"{target.path.as_posix()}: missing anchor for {destination} linked from {source_name}")
    return problems, checked


def _parse_index(text: str) -> _Index:
    """Return the link destinations and the column-zero quote lines of the agent index.

    A quote line begins ``> `` at column zero and its text is the remainder. Any quote line
    whose text equals the metadata-derived description satisfies the index, whatever other
    quote lines surround it. This is a plain text rule: indented lines and a quote marker
    without the following space do not count, and no blockquote, nesting or code-fence
    parsing applies.
    """
    quote_lines = tuple(line[2:] for line in text.splitlines() if line.startswith("> "))
    return _Index(tuple(_destinations_from(_tokens(text))), quote_lines)


def _canonical_docname(docname: str) -> bool:
    """Return whether a document name is a canonical relative POSIX path."""
    if not docname or docname.startswith("/") or "\\" in docname:
        return False
    parts = docname.split("/")
    return not any(part in ("", ".", "..") for part in parts) and "/".join(parts) == docname


def _published_documents(output: Path) -> tuple[str, ...] | None:
    """Return the document names the last clean build recorded, or ``None`` when absent."""
    path = output / ".doctrees" / INVENTORY_FILENAME
    if not path.is_file():
        return None
    return tuple(line for line in path.read_text(encoding="utf-8").splitlines() if line)


def _expected_pages(documents: tuple[str, ...]) -> list[Path]:
    """Return the Markdown page path each published document must produce."""
    return [Path(f"{docname}{PAGE_SUFFIX}") for docname in documents]


def _check_inventory(output: Path, documents: tuple[str, ...], pages: list[Path], index: _Index | None) -> list[str]:
    """Return a problem for every page or index entry that differs from the published inventory."""
    noncanonical = [
        f".doctrees/{INVENTORY_FILENAME}: noncanonical document name {docname!r}"
        for docname in documents
        if not _canonical_docname(docname)
    ]
    if noncanonical:
        return noncanonical
    problems: list[str] = []
    expected = _expected_pages(documents)
    for page in expected:
        if page not in pages:
            problems.append(f"missing Markdown page {page.as_posix()}")
    for page in pages:
        if page not in expected:
            problems.append(f"unexpected Markdown page {page.as_posix()}")
    if index is None:
        return [*problems, "llms.txt: file is missing"]
    expected_entries = [quote(page.as_posix(), safe="/") for page in expected] + [FULL_PAGE]
    entries = list(index.destinations)
    if entries != expected_entries:
        position = min(len(entries), len(expected_entries))
        for entry_position, (found_entry, wanted_entry) in enumerate(zip(entries, expected_entries, strict=False)):
            if found_entry != wanted_entry:
                position = entry_position
                break
        found = entries[position] if position < len(entries) else "no entry"
        wanted = expected_entries[position] if position < len(expected_entries) else "no entry"
        problems.append(f"llms.txt: entry {position + 1} is {found!r}, expected {wanted!r}")
    expected_description = _expected_description()
    if expected_description not in index.quote_lines:
        found = index.quote_lines[0] if index.quote_lines else ""
        problems.append(f"llms.txt: description line is {found!r}, expected {expected_description!r}")
    return problems


def _check_api_anchors(output: Path, pages: tuple[Path, ...]) -> list[str]:
    """Return a problem for every exported name without an anchor in ``api.md``."""
    api = output / "api.md"
    if Path("api.md") not in pages or not api.is_file():
        return ["api.md: file is missing"]
    anchors = _anchors(api)
    return [
        f"api.md: missing anchor cypher_dsl.{name}"
        for name in cypher_dsl.__all__
        if f"cypher_dsl.{name}" not in anchors
    ]


def _expected_description() -> str:
    """Return the description line ``llms.txt`` must carry, read from ``pyproject.toml``."""
    project = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    return f"cypher-dsl {project['version']}. {project['description']}"


def check_agent_surfaces(output: Path) -> Report:
    """Check one built output directory and return its counts and problems."""
    output = output.resolve()
    pages = _markdown_pages(output)
    documents = _published_documents(output)
    index_path = output / "llms.txt"
    index = _parse_index(index_path.read_text(encoding="utf-8")) if index_path.is_file() else None
    problems: list[str] = []
    if documents is None:
        problems.append(f".doctrees/{INVENTORY_FILENAME}: the build recorded no published document inventory")
        documents = ()
    else:
        problems.extend(_check_inventory(output, documents, pages, index))
    anchors: dict[Path, set[str]] = {}
    links = 0
    for page in pages:
        page_problems, page_links = _check_destinations(
            _destinations((output / page).read_text(encoding="utf-8")), output / page, output, anchors
        )
        problems.extend(page_problems)
        links += page_links
    if index is not None:
        index_problems, index_links = _check_destinations(index.destinations, index_path, output, anchors)
        problems.extend(index_problems)
        links += index_links
    problems.extend(_check_api_anchors(output, tuple(pages)))
    return Report(
        documents=documents,
        pages=len(pages),
        links=links,
        exports=len(cypher_dsl.__all__),
        problems=tuple(problems),
    )


@click.command()
@click.option(
    "--output",
    required=True,
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    help="Staged site to check.",
)
def main(output: Path) -> None:
    """Check a staged documentation site and exit non-zero on a problem."""
    report = check_agent_surfaces(output)
    for problem in report.problems:
        print(problem)
    print(
        f"{len(report.documents)} published documents, {report.pages} Markdown pages, "
        f"{report.links} internal links, {report.exports} exported names, {len(report.problems)} problems."
    )
    if report.problems:
        sys.exit(1)


if __name__ == "__main__":
    main()
