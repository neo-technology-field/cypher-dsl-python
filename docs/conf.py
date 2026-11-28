"""Sphinx configuration for the cypher-dsl documentation.

The build is offline. No inventory is downloaded, no example is executed and no
database connection is opened, so the same configuration works in CI and on a machine
without network access.

The published site contains the user documentation only. The contributor pages under
``contributor/`` and the records under ``adr/`` are repository documentation and are
excluded from the build. The API reference documents the ``cypher_dsl`` facade plus
``cypher_dsl.errors``, whose exception types callers import directly, through AutoAPI
directives; the remaining modules implement those names and are parsed without being
rendered as separate pages.

Every published page also gets a Markdown copy at the site root, with ``llms.txt`` and
``llms-full.txt`` beside it, so an agent can read the documentation without parsing HTML.
"""

from __future__ import annotations

import contextlib
import tomllib
from pathlib import Path
from typing import Any, ClassVar

import docutils.nodes as dn
import sphinx.addnodes as an
from pygments.lexers import CypherLexer
from pygments.token import Name, Operator
from sphinx.application import Sphinx
from sphinx.highlighting import lexers
from sphinx.util import logging
from sphinx_polyversion.api import LoadError, load

LOGGER = logging.getLogger(__name__)

# A plain make docs exports no metadata, so it gets neither the version chooser nor the
# warning a frozen copy carries.
with contextlib.suppress(LoadError):
    load(globals())


class ParameterCypherLexer(CypherLexer):
    """
    The Cypher lexer with query parameters and the operators Pygments omits.

    Pygments rejects ``$name`` and ``$``quoted name`` tokens, and every rendered statement
    in this documentation carries parameters. Its rule set also has no operator token for
    ``+ - * / % ^ ~``, so arithmetic and the regex match operator render as error tokens.
    Both are added here so highlighting succeeds instead of falling back to relaxed mode.
    """

    tokens: ClassVar[dict[str, list[tuple[str, Any]]]] = {
        **CypherLexer.tokens,
        "root": [
            (r"\$(?:[A-Za-z_][A-Za-z0-9_]*|`[^`]+`)", Name.Variable),
            (r"[+\-*/%^~]", Operator),
            *CypherLexer.tokens["root"],
        ],
    }


lexers["cypher"] = ParameterCypherLexer()

project = "cypher-dsl"
author = "Bert Radke"
copyright = "2026, Bert Radke"
language = "en"

extensions = [
    "sphinx.ext.autodoc",
    "autoapi.extension",
    "sphinx.ext.napoleon",
    "sphinx_llm.txt",
]

autoapi_type = "python"
autoapi_dirs = ["../src/cypher_dsl"]
autoapi_generate_api_docs = False

napoleon_google_docstring = True
napoleon_numpy_docstring = False
napoleon_use_rtype = False
# The facade classes document their fields in Google-style ``Attributes:`` sections. As
# ``:ivar:`` fields those descriptions create no domain objects, so they do not collide
# with the attribute entries the AutoAPI directive registers from the class fields.
napoleon_use_ivar = True

exclude_patterns = ["_build", "contributor", "adr", "superpowers"]

html_theme = "alabaster"
html_title = "cypher-dsl"
html_static_path = ["_static"]
html_css_files = ["docs.css"]
html_js_files = ["versions.js"]
templates_path = ["_templates"]
# The version chooser sits directly under the project heading, above the page tree.
html_sidebars = {
    "**": ["about.html", "versions.html", "searchfield.html", "navigation.html", "relations.html", "donate.html"]
}

llms_txt_suffix_mode = "replace"  # reading.md, not reading.html.md
llms_txt_nested_enabled = False  # the docs are flat; nested indexes add files
llms_txt_full_build = True  # replaces the hand-written corpus
llms_txt_suppress_unknown_node_warnings = ["meta"]  # required for the per-page description block

# The generated index blockquote and the package metadata both come from pyproject.toml,
# so they cannot disagree. The README is not read here. The prefix names the library
# version rather than calling it a release, because "release" is the project's word for a
# Neo4j release.
_pyproject = tomllib.loads((Path(__file__).parent.parent / "pyproject.toml").read_text(encoding="utf-8"))
version = release = _pyproject["project"]["version"]
llms_txt_description = f"cypher-dsl {version}. {_pyproject['project']['description']}"

# Read by sphinx-markdown-builder through sphinx-llm's second build.
markdown_docinfo = False  # no raw docinfo metadata in the Markdown
markdown_flavor = "github"
markdown_anchor_sections = True  # every heading gets <a id>, so #fragment links resolve
markdown_anchor_signatures = True  # every AutoAPI entry gets one too


def _replace_keyword_only_separator(app: Sphinx, doctree: dn.document, _docname: str) -> None:
    """Render the keyword-only ``*`` separator as plain text in the Markdown build.

    Sphinx wraps that separator in a ``docutils.nodes.abbreviation``, which carries the
    HTML tooltip. The Markdown builder has no visitor for the node and drops it, so the
    signature loses the separator. Replacing the node in the resolved doctree changes
    only the Markdown build; the HTML build keeps the abbreviation and its explanation.
    """
    if app.builder.name != "llms-markdown":
        return
    for abbreviation in doctree.findall(dn.abbreviation):
        parent = abbreviation.parent
        if (
            abbreviation.astext() == "*"
            and isinstance(parent, an.desc_sig_operator)
            and "keyword-only-separator" in parent.get("classes", ())
        ):
            abbreviation.replace_self(dn.Text("*"))


INVENTORY_FILENAME = "published_documents.txt"


def _published_documents(app: Sphinx) -> list[str]:
    """Return the published documents in toctree order, starting at the root document."""
    includes = app.env.toctree_includes
    order = [app.config.root_doc]

    def visit(docname: str) -> None:
        if docname in order:
            return
        order.append(docname)
        for child in includes.get(docname, ()):
            visit(child)

    for child in includes.get(app.config.root_doc, ()):
        visit(child)
    return order


def _record_inventory(app: Sphinx, exception: Exception | None) -> None:
    """Write the ordered published document names beside the doctrees after a clean build.

    The inventory is build bookkeeping rather than a published file: it lives in the
    doctree directory and the agent surface check reads it there. A clean build is one with
    no exception and no Sphinx warning, so a warning promoted by ``-W`` records nothing.
    """
    if exception is not None or app.builder.name != "html":
        return
    if app.statuscode != 0 or getattr(app, "_warncount", 0):
        return
    path = Path(app.doctreedir) / INVENTORY_FILENAME
    path.write_text("\n".join(_published_documents(app)) + "\n", encoding="utf-8")


def _reject_raw_html(_app: Sphinx, doctree: dn.document) -> None:
    """Reject raw HTML contributed by a published source document.

    The generated Markdown gate scans rendered HTML fragments for anchors only, so raw HTML
    in a source page would reach the published site unchecked. A ``raw`` node is the one
    reStructuredText construct that emits HTML verbatim, whether a directive or a role
    produced it; literal examples are ``literal_block`` text and stay valid. The diagnostic
    carries the source position, and the ``-W`` build turns it into a failure.
    """
    for node in doctree.findall(dn.raw):
        formats = {value.lower() for value in node.get("format", "").split()}
        if "html" in formats:
            LOGGER.warning(
                "raw HTML is not allowed in the published documentation; show HTML as a literal example instead",
                location=node,
            )


def setup(app: Sphinx) -> dict[str, object]:
    """Adjust resolved doctrees for the Markdown build, reject raw HTML and record the inventory."""
    app.connect("doctree-read", _reject_raw_html)
    app.connect("doctree-resolved", _replace_keyword_only_separator)
    app.connect("build-finished", _record_inventory, priority=900)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
