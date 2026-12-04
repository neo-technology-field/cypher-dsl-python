"""SEARCH subclauses attached to MATCH and OPTIONAL MATCH."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.clauses.where import Where
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import (
    ConditionInput,
    Expression,
    ExpressionInput,
    coerce_condition,
    coerce_expression,
)
from cypher_dsl.expressions.operators import Comparison
from cypher_dsl.expressions.values import Parameter, Variable, name
from cypher_dsl.fragment import Break, Indented, Line, Name, concat
from cypher_dsl.literals import validate_name

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope


class Search(AstNode, ABC):
    """A search-index query written as part of the MATCH that owns it.

    `SEARCH` is a subclause, not a clause of its own. It is built after the pattern of the
    `MATCH` or `OPTIONAL MATCH` that holds it and before that clause's filter. It names a
    binding from that pattern, an index and a query, and requires a limit. A score alias
    names a column the rest of the statement can read; the search itself cannot read it.
    """

    binding: Variable
    index: str | Parameter
    query: Expression
    limit: Expression
    score: Variable | None

    __slots__ = ("binding", "index", "query", "limit", "score")

    def __init__(
        self,
        binding: str | Variable,
        index: str | Parameter,
        query: ExpressionInput,
        limit: ExpressionInput,
        score: str | Variable | None,
    ) -> None:
        self.binding = _search_variable(binding, "binding")
        self.index = _search_index(index)
        self.query = coerce_expression(query)
        self.limit = coerce_expression(limit)
        self.score = None if score is None else _search_variable(score, "SCORE alias")

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the binding, index, query, options, limit and score in that order."""
        present = (self.binding, self.index, self.query, *self._option_children(), self.limit, self.score)
        return tuple(child for child in present if isinstance(child, AstNode))

    @property
    @abstractmethod
    def _index_kind(self) -> str:
        """Return the index keyword this form names."""

    @abstractmethod
    def _option_children(self) -> tuple[AstNode, ...]:
        """Return the form-specific expression children between the query and the limit."""

    @abstractmethod
    def _write_options(self, scope: Scope, writer: CypherWriter) -> None:
        """Write the form-specific options after the query."""

    @abstractmethod
    def _require_target(self, writer: CypherWriter) -> None:
        """Record the release and language this form needs."""

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        """Write the SEARCH and return the scope with its score alias bound."""
        self._require_target(writer)
        writer.text("SEARCH ")
        self.binding.build_cypher(scope, writer)
        writer.text(" IN (")
        body = writer.child()
        body.text(f"{self._index_kind} INDEX ")
        if isinstance(self.index, str):
            body.append(Name(self.index))
        else:
            self.index.build_cypher(scope, body)
        body.append(Line())
        body.text("FOR ")
        self.query.build_cypher(scope, body)
        self._write_options(scope, body)
        body.append(Line())
        body.text("LIMIT ")
        self.limit.build_cypher(scope, body)
        writer.append(Indented(concat(Break(), body.finish())))
        writer.append(Break())
        writer.text(")")
        if self.score is None:
            return scope
        alias = self.score.symbol.value
        writer.text(" SCORE AS ")
        writer.append(Name(alias))
        return scope.declare((alias,))


class VectorSearch(Search):
    """A vector-index search with an optional in-index filter.

    The query is a vector or a list the index can compare. ``where`` becomes the restricted
    ``WHERE`` inside ``SEARCH``; a membership test there requires Neo4j 2026.06 or later, and
    a filter on the enclosing match stays outside it.
    """

    where: Where | None

    __slots__ = ("where",)

    def __init__(
        self,
        binding: str | Variable,
        index: str | Parameter,
        query: ExpressionInput,
        limit: ExpressionInput,
        where: ConditionInput | None = None,
        score: str | Variable | None = None,
    ) -> None:
        self.where = None if where is None else Where(coerce_condition(where))
        super().__init__(binding, index, query, limit, score)

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(binding={self.binding!r}, index={self.index!r}, query={self.query!r}, "
            f"where={self.where!r}, limit={self.limit!r}, score={self.score!r})"
        )

    @property
    def _index_kind(self) -> str:
        return "VECTOR"

    def _option_children(self) -> tuple[AstNode, ...]:
        return (self.where,) if self.where is not None else ()

    def _write_options(self, scope: Scope, writer: CypherWriter) -> None:
        if self.where is None:
            return
        writer.append(Line())
        self.where.build_cypher(scope, writer)

    def _require_target(self, writer: CypherWriter) -> None:
        writer.state.require("SEARCH VECTOR INDEX", (2026, 1), "CYPHER 25")
        if self.where is not None and _contains_membership(self.where.predicate):
            writer.state.require("SEARCH IN FILTER", (2026, 6))


class FulltextSearch(Search):
    """A full-text index search with optional analyzer, skip and score.

    ``analyzer`` adds ``WITH ANALYZER`` to the query line and ``skip`` adds ``SKIP`` before
    the required limit. A filter belongs to the enclosing match, because a full-text search
    has no ``WHERE`` inside it.
    """

    analyzer: Expression | None
    skip: Expression | None

    __slots__ = ("analyzer", "skip")

    def __init__(
        self,
        binding: str | Variable,
        index: str | Parameter,
        query: ExpressionInput,
        limit: ExpressionInput,
        analyzer: ExpressionInput | None = None,
        skip: ExpressionInput | None = None,
        score: str | Variable | None = None,
    ) -> None:
        self.analyzer = None if analyzer is None else coerce_expression(analyzer)
        self.skip = None if skip is None else coerce_expression(skip)
        super().__init__(binding, index, query, limit, score)

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(binding={self.binding!r}, index={self.index!r}, query={self.query!r}, "
            f"analyzer={self.analyzer!r}, skip={self.skip!r}, limit={self.limit!r}, score={self.score!r})"
        )

    @property
    def _index_kind(self) -> str:
        return "FULLTEXT"

    def _option_children(self) -> tuple[AstNode, ...]:
        present = (self.analyzer, self.skip)
        return tuple(child for child in present if child is not None)

    def _write_options(self, scope: Scope, writer: CypherWriter) -> None:
        if self.analyzer is not None:
            writer.text(" WITH ANALYZER ")
            self.analyzer.build_cypher(scope, writer)
        if self.skip is not None:
            writer.append(Line())
            writer.text("SKIP ")
            self.skip.build_cypher(scope, writer)

    def _require_target(self, writer: CypherWriter) -> None:
        writer.state.require("SEARCH FULLTEXT INDEX", (2026, 9), "CYPHER 25")


def _search_variable(value: str | Variable, position: str) -> Variable:
    """Return a variable reference, rejecting a Python value the AST cannot hold."""
    if isinstance(value, str):
        return name(value)
    if isinstance(value, Variable):
        return value
    raise DslError(f"SEARCH {position} must be a variable name or a Variable, not {type(value).__name__}.")


def _search_index(value: str | Parameter) -> str | Parameter:
    """Return an index name or parameter, rejecting a Python value the AST cannot hold."""
    if isinstance(value, str):
        validate_name(value)
        return value
    if isinstance(value, Parameter):
        return value
    raise DslError(f"SEARCH index must be an index name or a parameter, not {type(value).__name__}.")


def _contains_membership(node: AstNode) -> bool:
    """Return whether an expression holds an ``IN`` comparison, ignoring non-expression children."""
    if isinstance(node, Comparison) and node.operator == "IN":
        return True
    return any(_contains_membership(child) for child in node.children if isinstance(child, Expression))


__all__ = ["FulltextSearch", "Search", "VectorSearch"]
