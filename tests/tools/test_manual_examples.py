"""Tests for the manual-examples extractor and its Click commands.

The archive is built in memory, so no test here opens a connection or reads a remote
repository. The committed examples themselves are exercised by
``tests/cypher_dsl/test_manual_examples.py``.
"""

from __future__ import annotations

import io
import json
import tarfile
from collections.abc import Callable
from pathlib import Path
from typing import Final

import click
import pytest
from click.testing import CliRunner

import tools.manual_examples.extract as extractor
from tools.manual_examples.extract import extract_page, split_statements
from tools.manual_examples.lexing import normalise

COMMIT: Final = "ea5073ae9a8e1a958fa3e722aaabbb6e0a6d5af8"
PAGE: Final = "clauses/match.adoc"


def _archive(pages: dict[str, str], commit: str = COMMIT) -> bytes:
    """Return a tar.gz shaped like codeload, with every page below modules/ROOT/pages."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for path, text in pages.items():
            body = text.encode("utf-8")
            member = tarfile.TarInfo(f"docs-cypher-{commit}/modules/ROOT/pages/{path}")
            member.size = len(body)
            archive.addfile(member, io.BytesIO(body))
    return buffer.getvalue()


def _tar(url: str, timeout: int) -> io.BytesIO:
    """Stand in for urlopen and fail if the extractor asks for the wrong commit."""
    assert url == f"https://codeload.github.com/neo4j/docs-cypher/tar.gz/{COMMIT}"
    assert timeout == 30
    return io.BytesIO(_archive({PAGE: SAMPLE_PAGE}))


SAMPLE_PAGE: Final = """An ignored include:
include::https://example.invalid/setup.adoc[]

[source, cypher, role=test-setup]
----
CREATE (n:Test {name: 'a'});
CREATE (m:Test {name: 'b'})
----

[source,cypher,role="test-skip"]
....
MATCH (n) RETURN n
....

[source, cypher]
----
MATCH (a) RETURN a;
MATCH (b) RETURN b
----
"""


def _write_examples(root: Path, pages: dict[str, dict[str, object]], commit: str = COMMIT) -> None:
    """Write a source pin and one JSON file per page below ``data/``."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "source.json").write_text(
        json.dumps(
            {
                "repository": "https://github.com/neo4j/docs-cypher",
                "branch": "cypher-25",
                "commit": commit,
                "default_server_version": "5.26",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    for name, page in pages.items():
        target = root / "data" / Path(name).with_suffix(".json")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(page, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _page(value: str, entries: list[dict[str, object]]) -> dict[str, object]:
    return {"page": value, "entries": entries}


def test_split_statements_cuts_only_outside_quotes_comments_and_brackets() -> None:
    source = (
        "MATCH (n {text: 'a;b'}) RETURN n; // a comment with ; inside\n"
        "MATCH (m) RETURN [1, {x: 2}; 3];\n"
        "RETURN `odd;name`"
    )

    assert split_statements(source) == [
        "MATCH (n {text: 'a;b'}) RETURN n;",
        " // a comment with ; inside\nMATCH (m) RETURN [1, {x: 2}; 3];",
        "\nRETURN `odd;name`",
    ]


def test_split_statements_omits_empty_segments_and_keeps_no_statements() -> None:
    assert split_statements(" ; \n ; ") == []
    assert split_statements("// only a comment\n") == []


def test_normalise_ignores_comments_and_runs_but_preserves_literal_text() -> None:
    assert normalise("MATCH (n)\n  // note\n RETURN n;") == "MATCH (n) RETURN n"
    assert normalise("RETURN 1/* note */+2") == "RETURN 1 +2"
    assert normalise('RETURN \'a  b\', "c\\"d", `e``f;g`;') == 'RETURN \'a  b\',"c\\"d",`e``f;g`'
    assert normalise("match (n) RETURN n ;") == "match (n) RETURN n"
    assert normalise("RETURN 'it\\'s'") == "RETURN 'it\\'s'"
    assert normalise("RETURN 'http://x'") == "RETURN 'http://x'"
    assert normalise('RETURN "/* keep */"') == 'RETURN "/* keep */"'
    assert normalise("RETURN `//keep`") == "RETURN `//keep`"
    assert normalise("RETURN `a``b`") == "RETURN `a``b`"
    assert normalise("RETURN `a\\`//b`") == "RETURN `a\\`"


def test_normalise_ignores_bracket_spacing_but_keeps_a_gap_between_tokens() -> None:
    assert normalise("RETURN {a:1, b: 2}") == normalise("RETURN {a: 1, b: 2}")
    assert normalise("RETURN [1,2,3]") == normalise("RETURN [1, 2, 3]")
    assert normalise("RETURN [ 1, 2 ]") == "RETURN [1,2]"
    assert normalise("MATCH (n:Person {name:'x'})") == normalise("MATCH (n:Person {name: 'x'})")
    assert normalise("MATCH (n) RETURN n") == "MATCH (n) RETURN n"
    assert normalise("RETURN 'a: b, c'") == "RETURN 'a: b, c'"
    assert normalise("RETURN a + b") == "RETURN a + b"


def test_a_block_may_use_a_dot_fence_and_a_quoted_or_unquoted_role() -> None:
    entries = extract_page(Path("clauses/match.adoc"), SAMPLE_PAGE)

    assert [(entry["id"], entry["block"], entry["statement"], entry["role"]) for entry in entries] == [
        ("clauses/match#1.1", 1, 1, "test-setup"),
        ("clauses/match#1.2", 1, 2, "test-setup"),
        ("clauses/match#2", 2, 1, "test-skip"),
        ("clauses/match#3.1", 3, 1, None),
        ("clauses/match#3.2", 3, 2, None),
    ]
    assert entries[0]["original"] == "CREATE (n:Test {name: 'a'});"
    assert entries[1]["original"] == "\nCREATE (m:Test {name: 'b'})"
    assert all(entry["status"] == "unclassified" for entry in entries)


def test_a_block_without_statements_is_kept_for_review() -> None:
    page = "[source, cypher]\n----\n// no statement here\n----\n"

    entries = extract_page(Path(PAGE), page)

    assert [(entry["id"], entry["statement"], entry["original"]) for entry in entries] == [
        ("clauses/match#1", 1, "// no statement here")
    ]


def test_a_trailing_comment_stays_with_the_statement_it_annotates() -> None:
    page = "[source, cypher]\n----\nMATCH (n) RETURN n;\n// note\n----\n"

    entries = extract_page(Path(PAGE), page)

    assert [(entry["id"], entry["statement"], entry["original"]) for entry in entries] == [
        ("clauses/match#1", 1, "MATCH (n) RETURN n;\n// note")
    ]


def test_a_source_block_without_a_closing_fence_is_rebuilt() -> None:
    with pytest.raises(ValueError, match="closing fence"):
        extract_page(Path(PAGE), "[source, cypher]\n----\nMATCH (n) RETURN n\n")


def test_a_repeated_closing_bracket_in_the_header_is_still_a_source_block() -> None:
    page = "[source,cypher,role=test-result-skip]]\n----\nMATCH (n) RETURN n\n----\n"

    assert [entry["role"] for entry in extract_page(Path(PAGE), page)] == ["test-result-skip"]


def test_a_source_header_for_another_language_is_not_a_cypher_block() -> None:
    page = "[source, javascript]\n----\nMATCH (n)\n----\n"

    assert extract_page(Path(PAGE), page) == []


def test_a_role_may_hold_a_comma_inside_quotes() -> None:
    page = '[source, cypher, role="a,b"]\n----\nMATCH (n) RETURN n\n----\n'

    assert [entry["role"] for entry in extract_page(Path(PAGE), page)] == ["a,b"]


def test_a_single_statement_keeps_the_body_verbatim_including_a_comment() -> None:
    page = "[source, cypher]\n----\n// setup\nCREATE (n)\n----\n"

    assert [entry["original"] for entry in extract_page(Path(PAGE), page)] == ["// setup\nCREATE (n)"]


def test_a_leading_blank_line_and_mixed_line_endings_are_kept() -> None:
    page = "[source, cypher]\n----\n\nMATCH (n) RETURN n\r\n----\n"

    assert [entry["original"] for entry in extract_page(Path(PAGE), page)] == ["\nMATCH (n) RETURN n"]

    page = "[source, cypher]\r----\rMATCH (n) RETURN n\r----\r"

    assert [entry["original"] for entry in extract_page(Path(PAGE), page)] == ["MATCH (n) RETURN n"]


def test_dump_writes_a_pin_and_one_file_per_page_and_refuses_an_existing_destination(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(extractor, "urlopen", _tar)
    destination = tmp_path / "examples"

    result = CliRunner().invoke(extractor.main, ["dump", str(destination), "--commit", COMMIT])

    assert result.exit_code == 0, result.output
    source = json.loads((destination / "source.json").read_text())
    committed = json.loads((extractor.ROOT / "source.json").read_text())
    assert source == {
        "repository": "https://github.com/neo4j/docs-cypher",
        "branch": "cypher-25",
        "commit": COMMIT,
        "default_server_version": committed["default_server_version"],
    }
    data = json.loads((destination / "data" / "clauses" / "match.json").read_text())
    assert data["page"] == PAGE
    assert [entry["id"] for entry in data["entries"]] == [
        "clauses/match#1.1",
        "clauses/match#1.2",
        "clauses/match#2",
        "clauses/match#3.1",
        "clauses/match#3.2",
    ]
    assert all(entry["status"] == "unclassified" for entry in data["entries"])

    destination.mkdir(exist_ok=True)
    refused = CliRunner().invoke(extractor.main, ["dump", str(destination), "--commit", COMMIT])
    assert refused.exit_code != 0
    assert "already exists" in refused.output


def test_dump_refuses_an_existing_empty_destination(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(extractor, "urlopen", _tar)
    destination = tmp_path / "examples"
    destination.mkdir()

    result = CliRunner().invoke(extractor.main, ["dump", str(destination), "--commit", COMMIT])

    assert result.exit_code != 0
    assert "already exists" in result.output
    assert not any(destination.iterdir())


def test_dump_rejects_a_commit_that_is_not_a_full_sha(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(extractor, "urlopen", _tar)

    result = CliRunner().invoke(extractor.main, ["dump", str(tmp_path / "examples"), "--commit", "abc"])

    assert result.exit_code != 0
    assert "40" in result.output


def test_a_candidate_is_created_at_its_resolved_path(tmp_path: Path) -> None:
    candidate = tmp_path / "a" / "b" / ".." / "c"

    created = extractor._new_candidate(candidate)

    assert created == (tmp_path / "a" / "c").resolve()
    assert created.is_dir()
    assert not (tmp_path / "a" / "b").exists()


def test_a_temporary_candidate_refuses_a_base_inside_the_examples(monkeypatch: pytest.MonkeyPatch) -> None:
    base = extractor.ROOT / "data" / "tmp-candidate"
    monkeypatch.setenv("TMPDIR", str(base))

    with pytest.raises(click.ClickException, match="Refusing"):
        extractor._new_candidate(None)

    assert not base.exists()


def test_check_is_green_for_the_recorded_commit_and_ignores_status_fields(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_examples(tmp_path, {PAGE: _page(PAGE, extract_page(Path(PAGE), SAMPLE_PAGE))})
    data = tmp_path / "data" / "clauses" / "match.json"
    page = json.loads(data.read_text())
    page["entries"][0].update(
        {"status": "modified", "transcription": "x", "expected": "X", "reason": "note", "server_version": "5.26"}
    )
    data.write_text(json.dumps(page, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    monkeypatch.setattr(extractor, "ROOT", tmp_path)
    monkeypatch.setattr(extractor, "urlopen", _tar)

    result = CliRunner().invoke(extractor.main, ["check"])

    assert result.exit_code == 0, result.output
    assert "5 entries" in result.output


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda entries: entries[0].update({"original": "CREATE (n)"}), "changed clauses/match#1.1"),
        (lambda entries: entries.pop(0), "added clauses/match#1.1"),
        (lambda entries: entries.append(dict(entries[0])), "duplicate clauses/match#1.1"),
    ],
    ids=["changed", "missing", "duplicate"],
)
def test_check_reports_drift_and_rejects_a_duplicate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mutate: Callable[[list[dict[str, object]]], object],
    message: str,
) -> None:
    entries = extract_page(Path(PAGE), SAMPLE_PAGE)
    for entry in entries:
        entry["status"] = "never"
    _write_examples(tmp_path, {PAGE: _page(PAGE, entries)})
    data = tmp_path / "data" / "clauses" / "match.json"
    page = json.loads(data.read_text())
    mutate(page["entries"])
    data.write_text(json.dumps(page, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    monkeypatch.setattr(extractor, "ROOT", tmp_path)
    monkeypatch.setattr(extractor, "urlopen", _tar)

    result = CliRunner().invoke(extractor.main, ["check"])

    assert result.exit_code != 0
    assert message in result.output


def test_check_reports_a_page_that_the_archive_no_longer_has(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _write_examples(tmp_path, {"clauses/removed.adoc": _page("clauses/removed.adoc", [])})
    monkeypatch.setattr(extractor, "ROOT", tmp_path)
    monkeypatch.setattr(extractor, "urlopen", _tar)

    result = CliRunner().invoke(extractor.main, ["check"])

    assert result.exit_code != 0
    assert "clauses/match.adoc" in result.output


@pytest.mark.parametrize(
    ("target", "change", "message"),
    [
        ("source.json", lambda value: value.update({"branch": "main"}), "must name"),
        ("data/clauses/match.json", lambda value: value.update({"page": "clauses/other.adoc"}), "must name page"),
        ("data/clauses/match.json", lambda value: value["entries"][0].update({"block": "1"}), "needs block as int"),
        ("data/clauses/match.json", lambda value: value["entries"][0].update({"id": "x#1"}), "does not start"),
    ],
    ids=["source", "page-path", "entry-type", "entry-prefix"],
)
def test_check_rejects_malformed_examples(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    target: str,
    change: Callable[[dict[str, object]], object],
    message: str,
) -> None:
    _write_examples(tmp_path, {PAGE: _page(PAGE, extract_page(Path(PAGE), SAMPLE_PAGE))})
    path = tmp_path / target
    value = json.loads(path.read_text())
    change(value)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    monkeypatch.setattr(extractor, "ROOT", tmp_path)
    monkeypatch.setattr(extractor, "urlopen", lambda *args, **kwargs: pytest.fail("check opened a connection"))

    result = CliRunner().invoke(extractor.main, ["check"])

    assert result.exit_code != 0
    assert message in result.output


def test_report_reads_only_committed_json(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    entries = extract_page(Path(PAGE), SAMPLE_PAGE)
    entries[0]["status"] = "modified"
    entries[1]["status"] = "never"
    _write_examples(tmp_path, {PAGE: _page(PAGE, entries)})
    monkeypatch.setattr(extractor, "ROOT", tmp_path)
    monkeypatch.setattr(extractor, "urlopen", lambda *args, **kwargs: pytest.fail("report opened a connection"))

    result = CliRunner().invoke(extractor.main, ["report"])

    assert result.exit_code == 0, result.output
    assert "5 entries across 1 pages, 1 transcribed (20.0%)" in result.output
    assert "unclassified:" in result.output
    assert "clauses/match.adoc  3" in result.output


def test_report_lists_the_entries_of_a_status(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    entries = extract_page(Path(PAGE), SAMPLE_PAGE)
    entries[0].update(
        {
            "status": "modified",
            "transcription": "clauses/match#keep_one",
            "expected": "CREATE (n:Test {name: 'a'})",
            "reason": "A trailing semicolon is dropped.",
        }
    )
    _write_examples(tmp_path, {PAGE: _page(PAGE, entries)})
    monkeypatch.setattr(extractor, "ROOT", tmp_path)

    result = CliRunner().invoke(extractor.main, ["report", "--status", "modified"])

    assert result.exit_code == 0, result.output
    assert "modified: 1" in result.output
    assert "clauses/match#1.1  modified  clauses/match#keep_one" in result.output
    assert "  original  CREATE (n:Test {name: 'a'});" in result.output
    assert "  expected  CREATE (n:Test {name: 'a'})" in result.output
    assert "  reason    A trailing semicolon is dropped." in result.output
    assert "transcribed (20.0%)" not in result.output


def test_report_verbose_lists_every_page(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    entries = extract_page(Path(PAGE), SAMPLE_PAGE)
    entries[0]["status"] = "modified"
    entries[1]["status"] = "never"
    entries[1]["gap"] = "loading"
    _write_examples(tmp_path, {PAGE: _page(PAGE, entries)})
    monkeypatch.setattr(extractor, "ROOT", tmp_path)

    result = CliRunner().invoke(extractor.main, ["report", "--verbose"])

    assert result.exit_code == 0, result.output
    assert "clauses/match.adoc  1/5 transcribed, 1 never, 3 unclassified" in result.output
    assert "never gaps:" in result.output
    assert "  loading: 1" in result.output
    assert "(clauses/match#1.2)" in result.output
