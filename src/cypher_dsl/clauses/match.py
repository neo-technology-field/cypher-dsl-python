"""MATCH and OPTIONAL MATCH clauses with an attached filter."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.clauses.base import Clause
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
    """A pattern-matching clause with the filter that belongs to it.

    `MATCH` does not finalise a statement. Its filter is rendered after the pattern, and a
    second call to `with_where` joins the predicate with ``AND`` instead of adding a second
    ``WHERE``.
    """

    pattern: GraphPattern
    optional: bool
    where: Where | None

    __slots__ = ("pattern", "optional", "where")

    def __init__(self, pattern: GraphPattern, optional: bool = False, where: Where | None = None) -> None:
        self.pattern = pattern
        self.optional = optional
        self.where = where
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(pattern={self.pattern!r}, optional={self.optional!r}, where={self.where!r})"

    def _validate(self) -> None:
        if not isinstance(self.pattern, GraphPattern):
            raise DslError(f"MATCH holds a graph pattern, not {type(self.pattern).__name__}.")
        if self.where is not None and not isinstance(self.where, Where):
            raise DslError(f"MATCH holds an attached filter node, not {type(self.where).__name__}.")

    def with_where(self, predicate: Condition) -> MatchClause:
        """Return a copy whose single filter also requires the predicate."""
        combined = predicate if self.where is None else self.where.predicate & predicate
        return MatchClause(self.pattern, self.optional, Where(combined))

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the pattern elements, then the attached filter when present."""
        present = (*self.pattern.patterns, self.where)
        return tuple(child for child in present if child is not None)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        keyword = "OPTIONAL MATCH " if self.optional else "MATCH "
        inner = writer.child()
        inner.text(keyword)
        clause_scope = self.pattern.build_cypher(scope, inner)
        clause = inner.finish()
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
    clause or an earlier clause is a reference and takes no label. The DSL rejects a label
    on it. An explicit property map on that reference is still rendered.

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
