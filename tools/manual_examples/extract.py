"""Extract, compare and report the Cypher Manual example statements.

``update`` writes a review candidate, ``diff`` compares one, ``dump`` writes a fresh
extraction, ``check`` compares the committed copy with the recorded commit and ``report``
counts statuses offline.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tarfile
import tempfile
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from typing import Final, cast
from urllib.request import Request, urlopen

import click

from tools.manual_examples.lexing import SCAN
from tools.manual_examples.review import (
    STATUSES,
    TRANSCRIBED_STATUSES,
    VALID_TEXT_STATUSES,
    Entries,
    Examples,
    PageFile,
    compare,
    merge,
    verify,
)

ROOT: Final = Path(__file__).resolve().parents[2] / "tests/cypher_dsl/manual_examples"
REPOSITORY: Final = "https://github.com/neo4j/docs-cypher"
BRANCH: Final = "cypher-25"
COMMIT: Final = "ea5073ae9a8e1a958fa3e722aaabbb6e0a6d5af8"
DEFAULT_SERVER_VERSION: Final = "2026.10"
ARCHIVE_URL: Final = "https://codeload.github.com/neo4j/docs-cypher/tar.gz/{commit}"
HEAD_URL: Final = "https://api.github.com/repos/neo4j/docs-cypher/commits/{branch}"

_SOURCE_HEADER = re.compile(r"^\[source\s*,\s*cypher\s*(?P<attributes>(?:,[^\]]*)?)\]+\s*$")
_FENCE = re.compile(r"^(?P<character>[-.])(?P=character){3,}\s*$")
_SHA = re.compile(r"^[0-9a-f]{40}$")
_OPENERS = {"(": ")", "[": "]", "{": "}"}
_ENTRY_TYPES: Final = {"id": str, "block": int, "statement": int, "original": str, "status": str}


def _latest_commit(branch: str) -> str:
    """Return the current head of the upstream documentation branch."""
    request = Request(
        HEAD_URL.format(branch=branch),
        headers={"Accept": "application/vnd.github+json", "User-Agent": "cypher-dsl-python-manual-examples"},
    )
    try:
        with urlopen(request, timeout=30) as response:
            value = json.load(response)
    except (OSError, ValueError) as error:
        raise click.ClickException(f"Cannot read the head of {branch}: {error}") from error
    sha = value.get("sha") if isinstance(value, dict) else None
    if not isinstance(sha, str) or not _SHA.fullmatch(sha):
        raise click.ClickException(f"GitHub returned no commit for {branch}.")
    return sha


def _head(branch: str) -> tuple[str, str]:
    """Return the head of the upstream branch and the source that resolved it."""
    git_error = "git is unavailable"
    try:
        result = subprocess.run(
            ["git", "ls-remote", "--heads", f"{REPOSITORY}.git", branch],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as error:
        git_error = str(error) or type(error).__name__
    else:
        if result.returncode == 0:
            for line in result.stdout.splitlines():
                parts = line.split()
                if len(parts) == 2 and parts[1] == f"refs/heads/{branch}" and _SHA.fullmatch(parts[0]):
                    return parts[0], "git"
            git_error = f"no head for {branch}"
        else:
            git_error = result.stderr.strip() or f"git exited {result.returncode}"
    try:
        return _latest_commit(branch), "api"
    except click.ClickException as error:
        raise click.ClickException(
            f"Cannot resolve the head of {branch} with git ({git_error}) or the GitHub API ({error.message})."
        ) from error


def split_statements(cypher: str) -> list[str]:
    """
    Split at semicolons outside brackets, strings and comments, without trimming.

    A slice that holds no statement token attaches to the previous statement, so a
    trailing comment stays with the example it annotates. A leading slice attaches to the
    statement after it. When no slice holds a statement, the result is empty.
    """
    slices: list[str] = []
    stack: list[str] = []
    start = 0
    for token in SCAN.finditer(cypher):
        if token.lastgroup != "delimiter":
            continue
        value = token.group(0)
        if value in _OPENERS:
            stack.append(value)
        elif value in _OPENERS.values():
            if stack and _OPENERS[stack[-1]] == value:
                stack.pop()
        elif value == ";" and not stack:
            slices.append(cypher[start : token.end()])
            start = token.end()
    slices.append(cypher[start:])
    statements: list[str] = []
    pending = ""
    for segment in slices:
        if _holds_statement(segment):
            statements.append(pending + segment)
            pending = ""
        elif statements:
            statements[-1] += segment
        else:
            pending += segment
    return statements


def _holds_statement(text: str) -> bool:
    """Return whether text holds a token other than whitespace, a comment or a semicolon."""
    return any(tok.lastgroup not in {"comment", "space"} and tok.group(0) != ";" for tok in SCAN.finditer(text))


def extract_page(page: str | PurePosixPath, text: str) -> Entries:
    """
    Return the Cypher source blocks on one page, each with status ``unclassified``.

    The opening fence line keeps its own newline, so the body starts on the next line.
    Only one trailing line ending of the body is removed before the closing fence; every
    other character survives. A block with no statement token is kept whole for a reviewer
    to give it a status.
    """
    prefix = PurePosixPath(page).with_suffix("").as_posix()
    lines = text.splitlines(keepends=True)
    entries: Entries = []
    block = 0
    index = 0
    while index < len(lines):
        header = _SOURCE_HEADER.match(lines[index].rstrip("\r\n"))
        if header is None:
            index += 1
            continue
        role = _role(header.group("attributes"))
        index += 1
        opening = _FENCE.match(lines[index].rstrip("\r\n")) if index < len(lines) else None
        if opening is None:
            continue
        block += 1
        character = opening.group("character")
        length = len(opening.group(0).strip())
        body: list[str] = []
        index += 1
        while index < len(lines):
            candidate = lines[index].rstrip("\r\n")
            closing = _FENCE.match(candidate)
            if closing and closing.group("character") == character and len(candidate.strip()) >= length:
                index += 1
                break
            body.append(lines[index])
            index += 1
        else:
            raise ValueError(f"{prefix}: source block {block} has no closing fence")
        original = _drop_one_newline("".join(body))
        statements = split_statements(original) or [original]
        for number, statement in enumerate(statements, 1):
            identifier = f"{prefix}#{block}" if len(statements) == 1 else f"{prefix}#{block}.{number}"
            entries.append(
                {"id": identifier, "block": block, "statement": number, "role": role}
                | {"original": statement, "status": "unclassified"}
            )
    return entries


def _drop_one_newline(text: str) -> str:
    """Drop exactly one trailing line ending before the closing fence."""
    if text.endswith("\r\n"):
        return text[:-2]
    if text.endswith(("\n", "\r")):
        return text[:-1]
    return text


def _role(attributes: str) -> str | None:
    """Return the unquoted ``role`` attribute, or `None` when the block has none."""
    for attribute in re.findall(r"(?:[^,\"']|\"[^\"]*\"|'[^']*')+", attributes):
        key, separator, value = attribute.strip().partition("=")
        if key == "role" and separator:
            value = value.strip()
            quoted = len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'"
            return str(value[1:-1] if quoted else value)
    return None


def read_pages(commit: str) -> Examples:
    """Read every Cypher source page from one archive member set, without unpacking it."""
    _require_sha(commit)
    pages: Examples = {}
    url = ARCHIVE_URL.format(commit=commit)
    try:
        with urlopen(url, timeout=30) as response, tarfile.open(fileobj=response, mode="r|gz") as archive:
            for member in archive:
                path = PurePosixPath(*PurePosixPath(member.name).parts[1:])
                if not member.isfile() or path.parts[:3] != ("modules", "ROOT", "pages") or path.suffix != ".adoc":
                    continue
                stream = archive.extractfile(member)
                if stream is None:
                    raise ValueError(f"Cannot read {path}")
                relative = PurePosixPath(*path.parts[3:])
                name = relative.as_posix()
                entries = extract_page(relative, stream.read().decode("utf-8"))
                if entries:
                    pages[name] = {"page": name, "entries": entries}
    except (OSError, UnicodeDecodeError, tarfile.TarError, ValueError) as error:
        raise click.ClickException(f"Cannot read {url}: {error}") from error
    if not pages:
        raise click.ClickException(f"The archive at {commit} holds no Cypher source blocks.")
    return dict(sorted(pages.items()))


def _require_sha(commit: str) -> None:
    if not _SHA.fullmatch(commit):
        raise click.ClickException(f"A commit must be the full 40-character hexadecimal SHA, not {commit!r}.")


def _read_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise click.ClickException(f"Cannot read {path}: {error}") from error


def _read_source(directory: Path) -> dict[str, object]:
    """Return the recorded revision from ``source.json`` in a manual-examples directory."""
    path = directory / "source.json"
    value = _read_json(path)
    if not isinstance(value, dict):
        raise click.ClickException(f"{path} must hold a JSON object.")
    if (value.get("repository"), value.get("branch")) != (REPOSITORY, BRANCH):
        raise click.ClickException(f"{path} must name {REPOSITORY} on {BRANCH}.")
    commit, default = value.get("commit"), value.get("default_server_version")
    if not isinstance(commit, str) or not _SHA.fullmatch(commit) or not isinstance(default, str):
        raise click.ClickException(f"{path} must hold a 40-character commit SHA and a default_server_version string.")
    return value


def _read_examples(directory: Path) -> Examples:
    """Read and validate every page file below ``directory/data``, rejecting a defect early."""
    _read_source(directory)
    pages: Examples = {}
    seen: set[str] = set()
    data = directory / "data"
    for path in sorted(data.glob("**/*.json")):
        named = path.relative_to(data).with_suffix(".adoc").as_posix()
        value = _read_json(path)
        if not isinstance(value, dict) or not isinstance(value.get("entries"), list):
            raise click.ClickException(f"{path} must hold an object with an entries list.")
        if value.get("page") != named:
            raise click.ClickException(f"{path} must name page {named}, not {value.get('page')!r}.")
        prefix = f"{named.removesuffix('.adoc')}#"
        for entry in value["entries"]:
            if not isinstance(entry, dict):
                raise click.ClickException(f"{path} holds an entry that is not an object.")
            for field, kind in _ENTRY_TYPES.items():
                field_value = entry.get(field)
                integer = isinstance(field_value, int) and not isinstance(field_value, bool)
                if field not in entry or not (integer if kind is int else isinstance(field_value, kind)):
                    raise click.ClickException(f"{path} entry {entry.get('id')!r} needs {field} as {kind.__name__}.")
            role = entry.get("role")
            if "role" not in entry or (role is not None and not isinstance(role, str)):
                raise click.ClickException(f"{path} entry {entry.get('id')!r} needs role as str or None.")
            identifier = entry["id"]
            if not isinstance(identifier, str) or not identifier.startswith(prefix):
                raise click.ClickException(f"{path} holds {identifier!r}, which does not start with {prefix}.")
            if identifier in seen:
                raise click.ClickException(f"{path} holds duplicate {identifier}.")
            seen.add(identifier)
        pages[named] = cast(PageFile, value)
    return pages


def _write_candidate(directory: Path, source: dict[str, object], pages: Examples) -> None:
    """Write ``source.json`` and one page file per page below ``directory/data``."""
    (directory / "source.json").write_text(json.dumps(source, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for page in pages.values():
        target = directory / "data" / Path(str(page["page"])).with_suffix(".json")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(page, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _guard_destination(resolved: Path) -> None:
    """Refuse a resolved destination that is the committed examples or lies inside them."""
    if resolved.is_relative_to((ROOT / "data").resolve()):
        raise click.ClickException(
            f"Refusing to write below {ROOT / 'data'}. Choose a destination outside the manual examples."
        )
    if resolved.is_relative_to(ROOT.resolve()):
        raise click.ClickException(
            f"Refusing to write inside {ROOT}. Choose a destination outside the manual examples."
        )


def _new_candidate(candidate: Path | None) -> Path:
    """Return an empty directory for a review candidate, refusing an existing path."""
    if candidate is None:
        base = Path(os.environ.get("TMPDIR") or os.environ.get("TEMP") or os.environ.get("TMP") or "/tmp").resolve()
        _guard_destination(base)
        return Path(tempfile.mkdtemp(prefix="manual-examples-", dir=base))
    destination = candidate.resolve()
    _guard_destination(destination)
    if destination.exists():
        raise click.ClickException(f"{destination} already exists. Choose a fresh destination for a review.")
    destination.mkdir(parents=True)
    return destination


def _source_for(commit: str, recorded: dict[str, object]) -> dict[str, object]:
    """Return a source object for commit, keeping the reviewed server default."""
    default = str(recorded.get("default_server_version") or DEFAULT_SERVER_VERSION)
    return {"repository": REPOSITORY, "branch": BRANCH, "commit": commit, "default_server_version": default}


@click.group(invoke_without_command=True)
@click.pass_context
def main(ctx: click.Context) -> None:
    """Maintain the Cypher Manual example statements."""
    if ctx.invoked_subcommand is None:
        ctx.invoke(update)


@main.command()
@click.option("--candidate", type=click.Path(path_type=Path), help="Empty directory for the review candidate.")
@click.option("--commit", help="Upstream commit to compare. Defaults to the current branch head.")
def update(candidate: Path | None, commit: str | None) -> None:
    """Compare the committed examples with upstream and write a review candidate."""
    recorded = _read_source(ROOT)
    branch, recorded_commit = str(recorded["branch"]), str(recorded["commit"])
    head, source = (commit, "commit") if commit is not None else _head(branch)
    _require_sha(head)
    click.echo(f"recorded {recorded_commit[:7]} -> {branch} head {head[:7]} ({source})")
    committed = _read_examples(ROOT)
    upstream = read_pages(head)
    lines, _ = compare(committed, upstream)
    click.echo("\n".join(lines))
    if len(lines) == 1:
        click.echo("no Cypher example changes")
        return
    destination = _new_candidate(candidate)
    _write_candidate(destination, _source_for(head, recorded), merge(committed, upstream))
    click.echo(str(destination))


@main.command()
@click.argument("candidate", type=click.Path(path_type=Path, exists=True, file_okay=False))
def diff(candidate: Path) -> None:
    """Compare the examples in CANDIDATE with the committed copy."""
    for line in compare(_read_examples(ROOT), _read_examples(candidate))[0]:
        click.echo(line)


@main.command()
@click.argument("destination", type=click.Path(path_type=Path))
@click.option("--commit", help="Upstream commit to extract. Defaults to the current branch head.")
def dump(destination: Path, commit: str | None) -> None:
    """Write a fresh unreviewed set of examples to DESTINATION."""
    destination = destination.resolve()
    _guard_destination(destination)
    if destination.exists():
        raise click.ClickException(f"{destination} already exists. Choose a fresh destination for a review.")
    recorded = _read_source(ROOT)
    selected = commit or _head(str(recorded["branch"]))[0]
    _require_sha(selected)
    pages = read_pages(selected)
    destination.mkdir(parents=True)
    _write_candidate(destination, _source_for(selected, recorded), pages)
    click.echo(f"wrote {len(pages)} pages to {destination}")


@main.command()
def check() -> None:
    """Compare the committed examples with the archive at the recorded commit."""
    recorded = _read_source(ROOT)
    commit = str(recorded["commit"])
    committed = _read_examples(ROOT)
    upstream = read_pages(commit)
    lines = verify(committed, upstream)
    if lines:
        click.echo("\n".join(lines))
        raise click.exceptions.Exit(1)
    total = sum(len(page["entries"]) for page in upstream.values())
    click.echo(f"examples match {commit}: {len(upstream)} pages, {total} entries.")


_STATUS_ORDER: Final = (
    "unmodified",
    "modified",
    "untranscribed",
    "not-yet",
    "never",
    "not-a-statement",
    "unclassified",
)


def _echo_field(label: str, text: str) -> None:
    """Print one field with its continuation lines aligned under the value."""
    prefix = f"  {label:<8}  "
    lines = text.splitlines() or [""]
    click.echo(f"{prefix}{lines[0]}")
    for line in lines[1:]:
        click.echo(f"{' ' * len(prefix)}{line}" if line else "")


def _echo_pages_with_status(pages: Examples, status: str) -> None:
    """Print each page that holds an entry with this status, and how many it holds."""
    rows = [
        (str(page["page"]), sum(1 for entry in page["entries"] if entry["status"] == status)) for page in pages.values()
    ]
    rows = [(name, count) for name, count in rows if count]
    if not rows:
        return
    click.echo(f"{status}:")
    for name, count in rows:
        click.echo(f"  {name}  {count}")
    click.echo()


def _echo_gaps(pages: Examples, status: str, verbose: bool) -> None:
    """Print the gap groups of one status, largest first."""
    groups: dict[str, list[str]] = defaultdict(list)
    for page in pages.values():
        for entry in page["entries"]:
            if entry["status"] == status:
                groups[str(entry.get("gap") or "no gap")].append(str(entry["id"]))
    if not groups:
        return
    ordered = sorted(groups, key=lambda gap: (-len(groups[gap]), gap))
    shown = ordered if verbose else ordered[:5]
    click.echo(f"{status} gaps:")
    for gap in shown:
        sample = f" ({', '.join(groups[gap][:3])})" if verbose else ""
        click.echo(f"  {gap}: {len(groups[gap])}{sample}")
    if len(ordered) > len(shown):
        click.echo(f"  ... {len(ordered) - len(shown)} more, use --verbose")
    click.echo()


def _report_summary(pages: Examples, verbose: bool) -> None:
    """Print the status totals, the pages that still need work and the largest gaps."""
    counts = Counter(str(entry["status"]) for page in pages.values() for entry in page["entries"])
    total = sum(counts.values())
    transcribed = sum(counts[status] for status in TRANSCRIBED_STATUSES)
    share = f" ({100 * transcribed / total:.1f}%)" if total else ""
    click.echo(f"{total} entries across {len(pages)} pages, {transcribed} transcribed{share}")
    click.echo()
    for status in _STATUS_ORDER:
        click.echo(f"  {status:<15}{counts[status]:>5}")
    click.echo()
    _echo_pages_with_status(pages, "untranscribed")
    _echo_pages_with_status(pages, "unclassified")
    if verbose:
        click.echo("pages:")
        for page in pages.values():
            page_counts = Counter(str(entry["status"]) for entry in page["entries"])
            written = sum(page_counts[status] for status in TRANSCRIBED_STATUSES)
            rest = ", ".join(
                f"{page_counts[status]} {status}"
                for status in _STATUS_ORDER
                if status not in TRANSCRIBED_STATUSES and page_counts[status]
            )
            suffix = f", {rest}" if rest else ""
            click.echo(f"  {page['page']}  {written}/{len(page['entries'])} transcribed{suffix}")
        click.echo()
    _echo_gaps(pages, "not-yet", verbose)
    if verbose:
        _echo_gaps(pages, "never", verbose)


def _report_entries(pages: Examples, statuses: tuple[str, ...]) -> None:
    """Print every entry of the selected statuses, with the text and fields it records."""
    for status in _STATUS_ORDER:
        if status not in statuses:
            continue
        selected = [entry for page in pages.values() for entry in page["entries"] if entry["status"] == status]
        click.echo(f"{status}: {len(selected)}")
        for entry in selected:
            click.echo()
            header = f"{entry['id']}  {status}"
            if entry.get("transcription"):
                header += f"  {entry['transcription']}"
            click.echo(header)
            if entry.get("gap"):
                _echo_field("gap", str(entry["gap"]))
            _echo_field("original", str(entry["original"]))
            if entry.get("expected"):
                _echo_field("expected", str(entry["expected"]))
            if entry.get("reason"):
                _echo_field("reason", str(entry["reason"]))
            audit = entry.get("audit_rejection")
            if isinstance(audit, dict):
                _echo_field("rejected", f"{audit['code']} — {audit['reason']}")
        click.echo()


@main.command()
@click.option(
    "--status",
    "statuses",
    multiple=True,
    type=click.Choice(VALID_TEXT_STATUSES),
    help="Audit only this status. Repeat for several. Defaults to both.",
)
def audit(statuses: tuple[str, ...]) -> None:
    """Send every stored text to a Neo4j server and report the rejections."""
    from tools.manual_examples.audit import audit_texts, print_reports

    pages = _read_examples(ROOT)
    recorded = _read_source(ROOT)
    reports = audit_texts(
        [entry for page in pages.values() for entry in page["entries"]],
        statuses or VALID_TEXT_STATUSES,
        str(recorded["default_server_version"]),
    )
    print_reports(reports)
    if any(report.rejected for report in reports):
        raise click.exceptions.Exit(1)


@main.command()
@click.option("--verbose", is_flag=True, help="Show every page and every gap group.")
@click.option(
    "--status",
    "statuses",
    multiple=True,
    type=click.Choice(sorted(STATUSES)),
    help="Print the entries of this status. Repeat for several.",
)
def report(verbose: bool, statuses: tuple[str, ...]) -> None:
    """Print status counts, or the entries of the selected statuses."""
    pages = _read_examples(ROOT)
    if statuses:
        _report_entries(pages, statuses)
    else:
        _report_summary(pages, verbose)


if __name__ == "__main__":
    main()
