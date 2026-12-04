"""MATCH and OPTIONAL MATCH clauses with an attached filter."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.clauses.base import Clause
from cypher_dsl.clauses.search import Search
from cypher_dsl.clauses.where import Where
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.operators import Condition
from cypher_dsl.fragment import Indented, Line, concat
from cypher_dsl.patterns.graph_pattern import GraphPattern

if TYPE_CHECKING:
    from cypher_dsl.builder import Builder
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.patterns.nodes import PatternElement
    from cypher_dsl.scope import Scope


class MatchClause(Clause):
    """A pattern-matching clause with the search and filter that belong to it.

    `MATCH` does not finalise a statement. A `SEARCH` attached to it renders after the
    pattern, then its filter. A second call to `with_where` joins the predicate with ``AND``
    instead of adding a second ``WHERE``, and a match holds at most one search.
    """

    pattern: GraphPattern
    optional: bool
    where: Where | None
    search: Search | None

    __slots__ = ("pattern", "optional", "where", "search")

    def __init__(
        self, pattern: GraphPattern, optional: bool = False, where: Where | None = None, search: Search | None = None
    ) -> None:
        self.pattern = pattern
        self.optional = optional
        self.where = where
        self.search = search
        self._validate()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(pattern={self.pattern!r}, optional={self.optional!r}, "
            f"where={self.where!r}, search={self.search!r})"
        )

    def _validate(self) -> None:
        if not isinstance(self.pattern, GraphPattern):
            raise DslError(f"MATCH holds a graph pattern, not {type(self.pattern).__name__}.")
        if self.where is not None and not isinstance(self.where, Where):
            raise DslError(f"MATCH holds an attached filter node, not {type(self.where).__name__}.")
        if self.search is not None and not isinstance(self.search, Search):
            raise DslError(f"MATCH holds a SEARCH node, not {type(self.search).__name__}.")

    def with_where(self, predicate: Condition) -> MatchClause:
        """Return a copy whose single filter also requires the predicate."""
        combined = predicate if self.where is None else self.where.predicate & predicate
        return MatchClause(self.pattern, self.optional, Where(combined), self.search)

    def with_search(self, search: Search) -> MatchClause:
        """Return a copy with the SEARCH this match owns, refusing a second one."""
        if self.search is not None:
            raise DslError("MATCH already has a SEARCH. Use a second MATCH clause for another SEARCH.")
        return MatchClause(self.pattern, self.optional, self.where, search)

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the pattern elements, then the search, then the attached filter when present."""
        present = (*self.pattern.patterns, self.search, self.where)
        return tuple(child for child in present if child is not None)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        keyword = "OPTIONAL MATCH " if self.optional else "MATCH "
        inner = writer.child()
        inner.text(keyword)
        clause_scope = self.pattern.build_cypher(scope, inner)
        clause = inner.finish()
        if self.search is not None:
            searched = writer.child()
            clause_scope = self.search.build_cypher(clause_scope, searched)
            clause = concat(clause, Indented(concat(Line(), searched.finish())))
        if self.where is not None:
            filtered = writer.child()
            self.where.build_cypher(clause_scope, filtered)
            clause = concat(clause, Indented(concat(Line(), filtered.finish())))
        writer.append(clause)
        return clause_scope


def match(*patterns: PatternElement) -> Builder:
    """
    Start a statement with a MATCH clause that finds every matching pattern.

    ``MATCH`` cannot end a statement, so another clause follows. A filter added with
    ``where`` belongs to this clause. A node that repeats a name already bound by the
    clause or an earlier clause is a reference, and its label and property map render as
    written.

    Example:
        >>> from cypher_dsl import Configuration, match, node, param
        >>> movie = node("Movie", name="m")
        >>> statement = match(movie).where(movie["released"] < param("year", 2000)).returning(movie["title"])
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (m:Movie) WHERE m.released < $year RETURN m.title'
    """
    from cypher_dsl.builder import Builder

    return Builder().match(*patterns)


def optional_match(*patterns: PatternElement) -> Builder:
    """
    Start a statement with an OPTIONAL MATCH clause that keeps rows without a match.

    A row whose pattern finds nothing survives with null bindings for the names the
    pattern declares. A filter added with ``where`` belongs to this clause. Like
    ``MATCH``, the clause does not finalise a statement.

    Example:
        >>> from cypher_dsl import Configuration, node, optional_match
        >>> statement = optional_match(node("Person", name="p")).returning("p")
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'OPTIONAL MATCH (p:Person) RETURN p'
    """
    from cypher_dsl.builder import Builder

    return Builder().optional_match(*patterns)


__all__ = ["MatchClause", "match", "optional_match"]
