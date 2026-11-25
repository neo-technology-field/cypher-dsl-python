"""Docs-only regressions for the agent surface gate and the staged documentation build."""

from __future__ import annotations

import importlib.util
import logging
import shutil
import stat
import subprocess
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote

import pytest
from docutils.core import publish_doctree

import cypher_dsl
from tools import build_docs, check_agent_surfaces, site_install

DESCRIPTION = check_agent_surfaces._expected_description()
CONF_PATH = Path(__file__).resolve().parents[2] / "docs" / "conf.py"


def _snapshot(root: Path) -> dict[str, bytes]:
    """Return every file under ``root`` by its relative path, with its bytes."""
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


def _write_site(
    root: Path,
    documents: list[str],
    page_text: dict[str, str] | None = None,
    page_entries: list[str] | None = None,
    inventory: list[str] | None = None,
    extra_pages: list[str] | None = None,
) -> Path:
    """Write a minimal built site with a build inventory, Markdown pages and an index."""
    doctrees = root / ".doctrees"
    doctrees.mkdir(parents=True)
    recorded = documents if inventory is None else inventory
    (doctrees / check_agent_surfaces.INVENTORY_FILENAME).write_text("\n".join(recorded) + "\n", encoding="utf-8")
    text = page_text or {}
    api = "\n".join(f'<a id="cypher_dsl.{name}"></a>' for name in cypher_dsl.__all__)
    for document in documents:
        default = api if document == "api" else f'<a id="{document}"></a>\n\n# {document}\n'
        page = root / f"{document}.md"
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(text.get(f"{document}.md", default), encoding="utf-8")
    for extra in extra_pages or ():
        page = root / f"{extra}.md"
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(f"# {extra}\n", encoding="utf-8")
    entries = page_entries if page_entries is not None else [f"{document}.md" for document in documents]
    lines = [
        "# cypher-dsl",
        "",
        f"> {DESCRIPTION}",
        "",
        "## Pages",
        "",
        *(f"- [{Path(entry).stem}]({entry})" for entry in entries),
        "",
        "## Optional",
        "",
        "- [llms-full.txt](llms-full.txt): Complete documentation.",
    ]
    (root / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (root / "llms-full.txt").write_text("# corpus\n", encoding="utf-8")
    return root


def _problems(root: Path) -> tuple[str, ...]:
    """Return the gate problems for one site."""
    return check_agent_surfaces.check_agent_surfaces(root).problems


def test_valid_site_has_no_problems(tmp_path: Path) -> None:
    site = _write_site(tmp_path / "site", ["index", "guide", "api"])
    assert _problems(site) == ()


def test_check_is_read_only(tmp_path: Path) -> None:
    site = _write_site(tmp_path / "site", ["index", "guide", "api"])
    before = _snapshot(site)

    assert _problems(site) == ()
    assert _snapshot(site) == before


def test_missing_inventory_is_reported(tmp_path: Path) -> None:
    site = _write_site(tmp_path / "site", ["index", "api"])
    (site / ".doctrees" / check_agent_surfaces.INVENTORY_FILENAME).unlink()

    assert any("published document inventory" in problem for problem in _problems(site))


def test_noncanonical_docname_is_reported(tmp_path: Path) -> None:
    site = _write_site(tmp_path / "site", ["index", "api"], inventory=["index", "../api"])
    assert ".doctrees/published_documents.txt: noncanonical document name '../api'" in _problems(site)


def test_extra_markdown_page_is_reported(tmp_path: Path) -> None:
    site = _write_site(tmp_path / "site", ["index", "api"], extra_pages=["stale"])
    assert "unexpected Markdown page stale.md" in _problems(site)


def test_space_in_a_docname_matches_the_quoted_page_url(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "my page", "api"],
        page_entries=["index.md", quote("my page.md"), "api.md"],
    )
    assert _problems(site) == ()


def test_page_omitted_from_markdown_and_index_is_reported(tmp_path: Path) -> None:
    site = _write_site(tmp_path / "site", ["index", "guide", "api"], page_entries=["index.md", "api.md"])
    (site / "guide.md").unlink()
    problems = _problems(site)
    assert "missing Markdown page guide.md" in problems
    assert "llms.txt: entry 2 is 'api.md', expected 'guide.md'" in problems


def test_reordered_index_entries_are_reported(tmp_path: Path) -> None:
    site = _write_site(tmp_path / "site", ["index", "guide", "api"], page_entries=["guide.md", "index.md", "api.md"])
    assert "llms.txt: entry 1 is 'guide.md', expected 'index.md'" in _problems(site)


def test_duplicate_index_entry_is_reported(tmp_path: Path) -> None:
    site = _write_site(tmp_path / "site", ["index", "guide", "api"], page_entries=["index.md", "index.md", "api.md"])
    assert "llms.txt: entry 2 is 'index.md', expected 'guide.md'" in _problems(site)


def test_extra_index_link_to_existing_file_is_reported(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_entries=["index.md", "guide.md", "api.md", "notes.txt"],
    )
    (site / "notes.txt").write_text("not a page\n", encoding="utf-8")
    assert "llms.txt: entry 4 is 'notes.txt', expected 'llms-full.txt'" in _problems(site)


def test_extra_external_index_entry_is_reported(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_entries=["index.md", "guide.md", "api.md", "https://example.com/docs"],
    )
    assert "llms.txt: entry 4 is 'https://example.com/docs', expected 'llms-full.txt'" in _problems(site)


@pytest.mark.parametrize(
    "entry",
    ["api.md#cypher_dsl.param", "api.md?view=plain", "./api.md"],
    ids=["fragment", "query", "dot-segment"],
)
def test_index_entry_must_be_the_whole_page_url(tmp_path: Path, entry: str) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_entries=["index.md", "guide.md", entry],
    )
    assert f"llms.txt: entry 3 is {entry!r}, expected 'api.md'" in _problems(site)


def test_link_with_escaped_bracket_label_is_checked(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={"index.md": r"[a \] b](guide.md)"},
    )
    assert _problems(site) == ()


def test_link_syntax_in_image_alt_is_not_a_destination(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={"index.md": "![Illustration [missing](missing.md)](figure.svg)\n"},
    )
    (site / "figure.svg").write_text("<svg></svg>\n", encoding="utf-8")
    assert _problems(site) == ()


def test_link_wrapping_an_image_is_checked(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={"index.md": "[![alt](figure.svg)](missing.md)\n"},
    )
    (site / "figure.svg").write_text("<svg></svg>\n", encoding="utf-8")
    assert "index.md: missing link target missing.md" in _problems(site)


@pytest.mark.parametrize("destination", ["guide.md/", "guide.md/.", "guide.md/..", "."])
def test_directory_url_does_not_name_a_file(tmp_path: Path, destination: str) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={"index.md": f"[guide]({destination})"},
    )
    assert f"index.md: missing link target {destination}" in _problems(site)


def test_directory_url_to_a_real_directory_does_not_name_a_file(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={"index.md": "[assets](assets/)"},
    )
    (site / "assets").mkdir()
    assert "index.md: missing link target assets/" in _problems(site)


def test_missing_description_line_is_reported(tmp_path: Path) -> None:
    site = _write_site(tmp_path / "site", ["index", "guide", "api"])
    text = (site / "llms.txt").read_text(encoding="utf-8")
    (site / "llms.txt").write_text(text.replace(f"> {DESCRIPTION}\n", ""), encoding="utf-8")
    assert f"llms.txt: description line is '', expected {DESCRIPTION!r}" in _problems(site)


def test_wrong_description_line_is_reported(tmp_path: Path) -> None:
    site = _write_site(tmp_path / "site", ["index", "guide", "api"])
    text = (site / "llms.txt").read_text(encoding="utf-8")
    (site / "llms.txt").write_text(text.replace(f"> {DESCRIPTION}", "> wrong"), encoding="utf-8")
    assert f"llms.txt: description line is 'wrong', expected {DESCRIPTION!r}" in _problems(site)


def test_indented_description_line_does_not_count(tmp_path: Path) -> None:
    site = _write_site(tmp_path / "site", ["index", "guide", "api"])
    text = (site / "llms.txt").read_text(encoding="utf-8")
    (site / "llms.txt").write_text(text.replace(f"> {DESCRIPTION}", f"  > {DESCRIPTION}"), encoding="utf-8")
    assert f"llms.txt: description line is '', expected {DESCRIPTION!r}" in _problems(site)


def test_quote_marker_without_a_space_does_not_count(tmp_path: Path) -> None:
    site = _write_site(tmp_path / "site", ["index", "guide", "api"])
    text = (site / "llms.txt").read_text(encoding="utf-8")
    (site / "llms.txt").write_text(text.replace(f"> {DESCRIPTION}", f">{DESCRIPTION}"), encoding="utf-8")
    assert f"llms.txt: description line is '', expected {DESCRIPTION!r}" in _problems(site)


def test_description_line_must_match_the_metadata_exactly(tmp_path: Path) -> None:
    site = _write_site(tmp_path / "site", ["index", "guide", "api"])
    text = (site / "llms.txt").read_text(encoding="utf-8")
    (site / "llms.txt").write_text(
        text.replace(f"> {DESCRIPTION}", f"> {DESCRIPTION} Extra."),
        encoding="utf-8",
    )
    assert f"llms.txt: description line is {f'{DESCRIPTION} Extra.'!r}, expected {DESCRIPTION!r}" in _problems(site)


def test_description_after_an_earlier_quote_is_accepted(tmp_path: Path) -> None:
    site = _write_site(tmp_path / "site", ["index", "guide", "api"])
    text = (site / "llms.txt").read_text(encoding="utf-8")
    (site / "llms.txt").write_text(
        text.replace(f"> {DESCRIPTION}", f"> Another note\n\n> {DESCRIPTION}"),
        encoding="utf-8",
    )
    assert _problems(site) == ()


def test_broken_link_with_escaped_bracket_label_is_reported(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={"index.md": r"[a \] b](missing.md)"},
    )
    assert "index.md: missing link target missing.md" in _problems(site)


def test_query_string_does_not_break_resolution(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={"index.md": "[view](guide.md?view=plain)"},
    )
    assert _problems(site) == ()


def test_percent_encoded_path_resolves(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={"index.md": "[encoded](gui%64e.md)"},
    )
    assert _problems(site) == ()


def test_root_relative_link_is_rejected(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={"index.md": "[root](/guide.md)"},
    )
    assert "index.md: root-relative link is not served by this site: /guide.md" in _problems(site)


def test_root_relative_link_from_nested_page_is_rejected(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "nested/page", "api"],
        page_text={"nested/page.md": "[root](/api.md)"},
    )
    assert "nested/page.md: root-relative link is not served by this site: /api.md" in _problems(site)


def test_percent_encoded_root_relative_link_is_rejected(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={"index.md": "[guide](%2Fguide.md)"},
    )
    assert "index.md: root-relative link is not served by this site: %2Fguide.md" in _problems(site)


def test_link_escaping_output_is_reported(tmp_path: Path) -> None:
    outside = tmp_path / "not-served.md"
    outside.write_text("outside\n", encoding="utf-8")
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={"index.md": "[outside](../not-served.md)"},
    )
    assert "index.md: link target escapes the output directory: ../not-served.md" in _problems(site)


def test_dot_segment_inside_the_output_still_resolves(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={"index.md": "[same](./guide.md)"},
    )
    assert _problems(site) == ()


@pytest.mark.parametrize(
    "target_text",
    [
        '```text\n<a id="fake"></a>\n```\n',
        'Use `<a id="fake"></a>` here.\n',
    ],
    ids=["fenced", "inline"],
)
def test_anchor_in_code_is_not_an_anchor(tmp_path: Path, target_text: str) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={"index.md": "[fake](guide.md#fake)", "guide.md": target_text},
    )
    assert "guide.md: missing anchor for guide.md#fake linked from index.md" in _problems(site)


def test_actual_html_anchor_resolves(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={"index.md": "[real](guide.md#real)", "guide.md": '<a id="real"></a>\n\n# Guide\n'},
    )
    assert _problems(site) == ()


def test_percent_encoded_fragment_resolves(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={"index.md": "[real](guide.md#real%2Dx)", "guide.md": '<a id="real-x"></a>\n\n# Guide\n'},
    )
    assert _problems(site) == ()


def test_entity_fragment_is_decoded_once(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={
            "index.md": "[entity](guide.md#x%26amp%3By)",
            "guide.md": '<a id="x&amp;amp;y"></a>\n\n# Guide\n',
        },
    )
    assert _problems(site) == ()


def test_entity_fragment_does_not_match_the_double_decoded_id(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "guide", "api"],
        page_text={
            "index.md": "[entity](guide.md#x%26amp%3By)",
            "guide.md": '<a id="x&amp;y"></a>\n\n# Guide\n',
        },
    )
    assert "guide.md: missing anchor for guide.md#x%26amp%3By linked from index.md" in _problems(site)


def test_case_mismatch_for_a_target_is_a_missing_target(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "new", "api"],
        page_text={"index.md": "[new](NEW.MD)\n"},
    )

    assert "index.md: missing link target NEW.MD" in _problems(site)


def test_directory_alias_to_a_served_file_resolves(tmp_path: Path) -> None:
    site = _write_site(
        tmp_path / "site",
        ["index", "api"],
        page_text={"index.md": "[asset](alias/asset.txt)\n"},
    )
    (site / "assets").mkdir()
    (site / "assets" / "asset.txt").write_text("asset\n", encoding="utf-8")
    (site / "alias").symlink_to(site / "assets", target_is_directory=True)

    assert _problems(site) == ()


def test_directory_alias_escape_is_rejected(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "asset.txt").write_text("asset\n", encoding="utf-8")
    site = _write_site(
        tmp_path / "site",
        ["index", "api"],
        page_text={"index.md": "[asset](alias/asset.txt)\n"},
    )
    (site / "alias").symlink_to(outside, target_is_directory=True)

    assert "index.md: link target escapes the output directory: alias/asset.txt" in _problems(site)


def test_terminal_alias_escape_is_rejected(tmp_path: Path) -> None:
    outside = tmp_path / "outside.txt"
    outside.write_text("outside\n", encoding="utf-8")
    site = _write_site(
        tmp_path / "site",
        ["index", "api"],
        page_text={"index.md": "[outside](outside.txt)\n"},
    )
    (site / "outside.txt").symlink_to(outside)

    assert "index.md: link target escapes the output directory: outside.txt" in _problems(site)


def _conf():
    """Load the Sphinx configuration as a module without starting a build."""
    spec = importlib.util.spec_from_file_location("task1_docs_conf", CONF_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _raw_html_diagnostics(caplog: pytest.LogCaptureFixture, rst: str) -> list[str]:
    """Run the source gate over one source string and return the diagnostics it logged."""
    with caplog.at_level(logging.WARNING, logger="sphinx"):
        _conf()._reject_raw_html(None, publish_doctree(rst, source_path="page.rst"))
    return [record.getMessage() for record in caplog.records if record.name == "sphinx.task1_docs_conf"]


@pytest.mark.parametrize(
    "rst",
    [
        "Page\n====\n\n.. raw:: html\n\n   <div>raw</div>\n",
        "Page\n====\n\n.. role:: raw-html(raw)\n   :format: html\n\nText :raw-html:`<b>raw</b>`.\n",
    ],
    ids=["directive", "role"],
)
def test_raw_html_source_fails_with_a_diagnostic(caplog: pytest.LogCaptureFixture, rst: str) -> None:
    assert _raw_html_diagnostics(caplog, rst) == [
        "raw HTML is not allowed in the published documentation; show HTML as a literal example instead"
    ]


def test_raw_html_literal_example_is_not_rejected(caplog: pytest.LogCaptureFixture) -> None:
    rst = 'Page\n====\n\nLiteral example::\n\n   <a href="missing.md"><div>raw</div></a>\n'
    assert _raw_html_diagnostics(caplog, rst) == []


class _App:
    """The Sphinx application attributes the inventory hook reads."""

    def __init__(
        self,
        includes: dict[str, list[str]],
        builder: str = "html",
        statuscode: int = 0,
        warncount: int = 0,
    ) -> None:
        self.builder = SimpleNamespace(name=builder)
        self.env = SimpleNamespace(toctree_includes=includes)
        self.config = SimpleNamespace(root_doc="index")
        self.statuscode = statuscode
        self._warncount = warncount
        self.doctreedir = "/unused"


def test_published_documents_follow_toctree_order() -> None:
    conf = _conf()
    app = _App({"index": ["a", "b"], "a": ["a1"]})
    assert conf._published_documents(app) == ["index", "a", "a1", "b"]


def test_clean_build_writes_the_inventory(tmp_path: Path) -> None:
    doctrees = tmp_path / ".doctrees"
    doctrees.mkdir()
    app = _App({"index": ["new"]})
    app.doctreedir = str(doctrees)

    _conf()._record_inventory(app, None)

    assert (doctrees / check_agent_surfaces.INVENTORY_FILENAME).read_text(encoding="utf-8") == "index\nnew\n"


def test_warning_as_error_build_writes_no_inventory(tmp_path: Path) -> None:
    doctrees = tmp_path / ".doctrees"
    doctrees.mkdir()
    app = _App({"index": ["new"]}, warncount=1)
    app.doctreedir = str(doctrees)

    _conf()._record_inventory(app, None)

    assert not (doctrees / check_agent_surfaces.INVENTORY_FILENAME).exists()


def test_failed_build_writes_no_inventory(tmp_path: Path) -> None:
    doctrees = tmp_path / ".doctrees"
    doctrees.mkdir()
    app = _App({"index": ["new"]})
    app.doctreedir = str(doctrees)

    _conf()._record_inventory(app, RuntimeError("build failed"))

    assert not (doctrees / check_agent_surfaces.INVENTORY_FILENAME).exists()


def test_markdown_sub_build_writes_no_inventory(tmp_path: Path) -> None:
    doctrees = tmp_path / ".doctrees"
    doctrees.mkdir()
    app = _App({"index": ["new"]}, builder="llms-markdown")
    app.doctreedir = str(doctrees)

    _conf()._record_inventory(app, None)

    assert not (doctrees / check_agent_surfaces.INVENTORY_FILENAME).exists()


def _api_directives() -> str:
    """Return Python domain directives that give every exported name a signature anchor."""
    return "\n\n".join(f".. py:class:: cypher_dsl.{name}\n\n   Export fixture." for name in cypher_dsl.__all__)


def _write_project(project: Path, pages: list[str]) -> Path:
    """Write a disposable Sphinx project whose configuration reuses the repository's hooks."""
    source = project / "source"
    source.mkdir(parents=True)
    (source / "conf.py").write_text(
        "\n".join(
            [
                "import importlib.util",
                "from pathlib import Path",
                f"_path = Path({str(CONF_PATH)!r})",
                "_spec = importlib.util.spec_from_file_location('task1_docs_conf', _path)",
                "_docs_conf = importlib.util.module_from_spec(_spec)",
                "_spec.loader.exec_module(_docs_conf)",
                "setup = _docs_conf.setup",
                "project = 'fixture'",
                "extensions = ['sphinx_llm.txt']",
                "llms_txt_suffix_mode = 'replace'",
                "llms_txt_full_build = True",
                "llms_txt_nested_enabled = False",
                "llms_txt_suppress_unknown_node_warnings = ['meta']",
                f"llms_txt_description = {DESCRIPTION!r}",
                "markdown_flavor = 'github'",
                "markdown_anchor_sections = True",
                "markdown_anchor_signatures = True",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    _write_index(source, pages)
    for page in pages:
        if page == "api":
            body = _api_directives()
        elif page == "page":
            body = (
                ".. py:function:: keyword_only(a, *, b)\n\n"
                "   Signature fixture.\n\n"
                ".. _page-section:\n\n"
                "Section\n-------\n\n"
                "See :doc:`api` and :ref:`page-section`.\n\n"
                "Literal example::\n\n"
                '   <a href="missing.md"><div>raw</div></a>\n'
            )
        else:
            body = "Body.\n"
        (source / f"{page}.rst").write_text(
            f"{page.title()}\n{'=' * len(page)}\n\n.. meta::\n   :description: Fixture {page}\n\n{body}",
            encoding="utf-8",
        )
    return source


def _write_index(source: Path, pages: list[str]) -> None:
    """Write the root document with one toctree over ``pages``."""
    entries = "".join(f"   {page}\n" for page in pages)
    (source / "index.rst").write_text(
        f"Fixture\n=======\n\n.. meta::\n   :description: Fixture index\n\n.. toctree::\n\n{entries}",
        encoding="utf-8",
    )


def test_build_installs_a_validated_site(tmp_path: Path) -> None:
    source = _write_project(tmp_path / "project", ["page", "api"])
    destination = tmp_path / "project" / "_build" / "html"

    build_docs.build_docs(source, destination)

    assert (destination / "index.md").is_file()
    assert (destination / "page.md").is_file()
    assert (destination / "api.md").is_file()
    assert (destination / "page.html").is_file()
    assert (destination / "llms.txt").is_file()
    assert (destination / "llms-full.txt").is_file()
    inventory = destination / ".doctrees" / check_agent_surfaces.INVENTORY_FILENAME
    assert inventory.read_text(encoding="utf-8") == "index\npage\napi\n"
    assert "\\*," in (destination / "page.md").read_text(encoding="utf-8")
    assert "keyword-only-separator" in (destination / "page.html").read_text(encoding="utf-8")
    page_markdown = (destination / "page.md").read_text(encoding="utf-8")
    assert "[Api](api.md)" in page_markdown
    assert "#page-section" in page_markdown
    assert '<a href="missing.md"><div>raw</div></a>' in page_markdown
    assert stat.S_IMODE(destination.stat().st_mode) == 0o755
    assert not [entry for entry in destination.parent.iterdir() if entry.name.startswith(".html.staging-")]


def test_raw_html_source_fails_before_replacing_the_site(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    project = tmp_path / "project"
    source = _write_project(project, ["page", "api"])
    destination = project / "_build" / "html"
    build_docs.build_docs(source, destination)
    before = _snapshot(destination)
    page = source / "page.rst"
    page.write_text(
        page.read_text(encoding="utf-8") + "\n.. raw:: html\n\n   <div>raw</div>\n",
        encoding="utf-8",
    )

    with pytest.raises(subprocess.CalledProcessError) as failure:
        build_docs.build_docs(source, destination)

    captured = capfd.readouterr()
    assert list(failure.value.cmd[1:4]) == ["-m", "sphinx", "-W"]
    assert "raw HTML is not allowed" in captured.err
    assert "page.rst:" in captured.err
    assert _snapshot(destination) == before
    assert not [entry for entry in destination.parent.iterdir() if entry.name.startswith(".html.staging-")]


def test_rebuild_drops_a_renamed_page_from_both_outputs(tmp_path: Path) -> None:
    project = tmp_path / "project"
    source = _write_project(project, ["page", "api"])
    destination = project / "_build" / "html"
    build_docs.build_docs(source, destination)
    assert (destination / "page.md").is_file()
    assert (destination / "page.html").is_file()

    (source / "page.rst").rename(source / "newpage.rst")
    _write_index(source, ["newpage", "api"])
    build_docs.build_docs(source, destination)

    assert not (destination / "page.md").exists()
    assert not (destination / "page.html").exists()
    assert (destination / "newpage.md").is_file()
    assert (destination / "newpage.html").is_file()
    assert (destination / "api.md").is_file()


def test_failed_strict_build_keeps_the_previous_site(tmp_path: Path) -> None:
    project = tmp_path / "project"
    source = _write_project(project, ["page", "api"])
    destination = project / "_build" / "html"
    build_docs.build_docs(source, destination)
    before = _snapshot(destination)

    (source / "index.rst").write_text(
        (source / "index.rst").read_text(encoding="utf-8") + "\n.. toctree::\n\n   missing\n",
        encoding="utf-8",
    )
    with pytest.raises(subprocess.CalledProcessError) as failure:
        build_docs.build_docs(source, destination)

    assert list(failure.value.cmd[1:4]) == ["-m", "sphinx", "-W"]
    assert _snapshot(destination) == before
    assert not [entry for entry in destination.parent.iterdir() if entry.name.startswith(".html.staging-")]


def test_failed_validation_keeps_the_previous_site(tmp_path: Path) -> None:
    project = tmp_path / "project"
    source = _write_project(project, ["page", "api"])
    destination = project / "_build" / "html"
    build_docs.build_docs(source, destination)
    before = _snapshot(destination)

    (source / "api.rst").write_text("Api\n===\n\nNo anchors.\n", encoding="utf-8")
    with pytest.raises(subprocess.CalledProcessError) as failure:
        build_docs.build_docs(source, destination)

    assert list(failure.value.cmd[1:4]) == ["-m", "tools.check_agent_surfaces", "--output"]
    assert _snapshot(destination) == before
    assert not [entry for entry in destination.parent.iterdir() if entry.name.startswith(".html.staging-")]


def test_first_build_failure_creates_no_destination(tmp_path: Path) -> None:
    project = tmp_path / "project"
    source = _write_project(project, ["api"])
    destination = project / "_build" / "html"
    (source / "index.rst").write_text(
        (source / "index.rst").read_text(encoding="utf-8") + "\n.. toctree::\n\n   missing\n",
        encoding="utf-8",
    )

    with pytest.raises(subprocess.CalledProcessError) as failure:
        build_docs.build_docs(source, destination)

    assert list(failure.value.cmd[1:4]) == ["-m", "sphinx", "-W"]
    assert not destination.exists()


def test_failed_promotion_restores_the_previous_site(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    project = tmp_path / "project"
    source = _write_project(project, ["api"])
    destination = project / "_build" / "html"
    build_docs.build_docs(source, destination)
    before = _snapshot(destination)
    rename = Path.rename

    def fail_forward(self: Path, target: Path) -> Path:
        if self.name.startswith(".html.staging-"):
            raise OSError("promotion failed")
        return rename(self, target)

    with monkeypatch.context() as patched:
        patched.setattr(Path, "rename", fail_forward)
        with pytest.raises(OSError, match="promotion failed"):
            build_docs.build_docs(source, destination)

    assert _snapshot(destination) == before
    assert not [entry for entry in destination.parent.iterdir() if entry.name.startswith(".html.")]


def test_unrestorable_promotion_keeps_and_reports_the_previous_site(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = tmp_path / "project"
    source = _write_project(project, ["api"])
    destination = project / "_build" / "html"
    build_docs.build_docs(source, destination)
    before = _snapshot(destination)
    rename = Path.rename

    def fail_promotion_and_restore(self: Path, target: Path) -> Path:
        if self.name.startswith((".html.staging-", ".html.previous-")):
            raise OSError("rename refused")
        return rename(self, target)

    with monkeypatch.context() as patched:
        patched.setattr(Path, "rename", fail_promotion_and_restore)
        with pytest.raises(RuntimeError, match="previous site") as failure:
            build_docs.build_docs(source, destination)

    backups = [entry for entry in destination.parent.iterdir() if entry.name.startswith(".html.previous-")]
    assert len(backups) == 1
    assert str(backups[0]) in str(failure.value)
    assert _snapshot(backups[0]) == before
    assert not destination.exists()
    assert not any(entry.name.startswith(".html.staging-") for entry in destination.parent.iterdir())


def test_interrupt_during_promotion_restores_the_previous_site(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    project = tmp_path / "project"
    source = _write_project(project, ["api"])
    destination = project / "_build" / "html"
    build_docs.build_docs(source, destination)
    before = _snapshot(destination)
    rename = Path.rename

    def interrupt_forward(self: Path, target: Path) -> Path:
        if self.name.startswith(".html.staging-"):
            raise KeyboardInterrupt
        return rename(self, target)

    with monkeypatch.context() as patched:
        patched.setattr(Path, "rename", interrupt_forward)
        with pytest.raises(KeyboardInterrupt):
            build_docs.build_docs(source, destination)

    assert _snapshot(destination) == before
    assert not [entry for entry in destination.parent.iterdir() if entry.name.startswith(".html.")]


def test_interrupt_just_after_the_move_aside_restores_the_previous_site(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = tmp_path / "project"
    source = _write_project(project, ["api"])
    destination = project / "_build" / "html"
    build_docs.build_docs(source, destination)
    before = _snapshot(destination)
    rename = Path.rename

    def interrupt_after_move(self: Path, target: Path) -> Path:
        result = rename(self, target)
        if self.name == "html" and target.name.startswith(".html.previous-"):
            raise KeyboardInterrupt
        return result

    with monkeypatch.context() as patched:
        patched.setattr(Path, "rename", interrupt_after_move)
        with pytest.raises(KeyboardInterrupt):
            build_docs.build_docs(source, destination)

    assert _snapshot(destination) == before
    assert not [entry for entry in destination.parent.iterdir() if entry.name.startswith(".html.")]


def test_unrestorable_interrupt_keeps_and_reports_the_previous_site(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = tmp_path / "project"
    source = _write_project(project, ["api"])
    destination = project / "_build" / "html"
    build_docs.build_docs(source, destination)
    before = _snapshot(destination)
    rename = Path.rename

    def interrupt_then_refuse_restore(self: Path, target: Path) -> Path:
        if self.name.startswith(".html.staging-"):
            raise KeyboardInterrupt
        if self.name.startswith(".html.previous-"):
            raise OSError("restore refused")
        return rename(self, target)

    with monkeypatch.context() as patched:
        patched.setattr(Path, "rename", interrupt_then_refuse_restore)
        with pytest.raises(RuntimeError, match="previous site") as failure:
            build_docs.build_docs(source, destination)

    backups = [entry for entry in destination.parent.iterdir() if entry.name.startswith(".html.previous-")]
    assert len(backups) == 1
    assert str(backups[0]) in str(failure.value)
    assert _snapshot(backups[0]) == before
    assert not destination.exists()


def test_interrupt_during_restore_before_it_moves_reports_the_backup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = tmp_path / "project"
    source = _write_project(project, ["api"])
    destination = project / "_build" / "html"
    build_docs.build_docs(source, destination)
    before = _snapshot(destination)
    rename = Path.rename

    def fail_promotion_then_interrupt_restore(self: Path, target: Path) -> Path:
        if self.name.startswith(".html.staging-"):
            raise OSError("promotion failed")
        if self.name.startswith(".html.previous-"):
            raise KeyboardInterrupt
        return rename(self, target)

    with monkeypatch.context() as patched:
        patched.setattr(Path, "rename", fail_promotion_then_interrupt_restore)
        with pytest.raises(RuntimeError, match="previous site") as failure:
            build_docs.build_docs(source, destination)

    backups = [entry for entry in destination.parent.iterdir() if entry.name.startswith(".html.previous-")]
    assert len(backups) == 1
    assert str(backups[0]) in str(failure.value)
    assert _snapshot(backups[0]) == before
    assert not destination.exists()


def test_interrupt_after_the_restore_moves_propagates_the_interrupt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = tmp_path / "project"
    source = _write_project(project, ["api"])
    destination = project / "_build" / "html"
    build_docs.build_docs(source, destination)
    before = _snapshot(destination)
    rename = Path.rename

    def fail_promotion_then_interrupt_after_restore(self: Path, target: Path) -> Path:
        if self.name.startswith(".html.staging-"):
            raise OSError("promotion failed")
        result = rename(self, target)
        if self.name.startswith(".html.previous-"):
            raise KeyboardInterrupt
        return result

    with monkeypatch.context() as patched:
        patched.setattr(Path, "rename", fail_promotion_then_interrupt_after_restore)
        with pytest.raises(KeyboardInterrupt) as failure:
            build_docs.build_docs(source, destination)

    assert isinstance(failure.value.__context__, OSError)
    assert _snapshot(destination) == before
    assert not [entry for entry in destination.parent.iterdir() if entry.name.startswith(".html.")]


def test_a_failed_backup_removal_does_not_fail_a_successful_promotion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    destination = tmp_path / "html"
    destination.mkdir()
    (destination / "index.html").write_text("previous", encoding="utf-8")
    staging = tmp_path / "staging"
    staging.mkdir()
    (staging / "index.html").write_text("new", encoding="utf-8")
    real_rmtree = shutil.rmtree

    def fail_backup_removal(path: str | Path, *args: object, **kwargs: object) -> None:
        if Path(path).name.startswith(".html.previous-"):
            raise PermissionError("cannot remove")
        real_rmtree(path, *args, **kwargs)

    monkeypatch.setattr(shutil, "rmtree", fail_backup_removal)

    site_install.install(staging, destination)

    assert (destination / "index.html").read_text(encoding="utf-8") == "new"
    assert not staging.exists()
    backups = [entry for entry in tmp_path.iterdir() if entry.name.startswith(".html.previous-")]
    assert len(backups) == 1
    error = capsys.readouterr().err
    assert str(backups[0]) in error
    assert "The new site is installed." in error
