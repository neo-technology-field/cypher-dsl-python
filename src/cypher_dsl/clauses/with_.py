"""The WITH clause and its attached filter."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, ClassVar

from cypher_dsl.ast import AstNode
from cypher_dsl.clauses.projection import ProjectionClause
from cypher_dsl.clauses.where import Where
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import Expression
from cypher_dsl.expressions.functions import RawExpression
from cypher_dsl.expressions.operators import Condition
from cypher_dsl.expressions.values import AliasedExpression, SortItem, Variable
from cypher_dsl.fragment import Indented, Line, concat

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope


class WithClause(ProjectionClause):
    """A projection that ends one query part and starts the next.

    A bare ``raw()`` item is kept as trusted text and makes the names this projection
    supplies unknown to later clauses; an aliased raw item supplies its declared name.
    """

    keyword: ClassVar[str] = "WITH"

    where: Where | None

    __slots__ = ("where",)

    def __init__(
        self,
        expressions: tuple[Expression, ...],
        distinct: bool = False,
        where: Where | None = None,
        *,
        group_by: tuple[Expression, ...] = (),
        group_all: bool = False,
        order_by: tuple[Expression | SortItem, ...] = (),
        skip: Expression | None = None,
        limit: Expression | None = None,
    ) -> None:
        super().__init__(
            expressions,
            distinct,
            group_by=group_by,
            group_all=group_all,
            order_by=order_by,
            skip=skip,
            limit=limit,
        )
        self.where = where
        self._validate_with()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(expressions={self.expressions!r}, distinct={self.distinct!r}, "
            f"group_by={self.group_by!r}, group_all={self.group_all!r}, order_by={self.order_by!r}, "
            f"skip={self.skip!r}, limit={self.limit!r}, where={self.where!r})"
        )

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the projected expressions, the modifiers in render order, then the filter."""
        present = (*self.expressions, *self.group_by, *self.order_by, self.skip, self.limit, self.where)
        return tuple(child for child in present if child is not None)

    def _validate_with(self) -> None:
        for expression in self.expressions:
            if not isinstance(expression, (Variable, AliasedExpression, RawExpression)):
                raise DslError(
                    "WITH requires an alias for a non-variable projection item. "
                    "Use .alias(name) so the projected value has a name for the next query part."
                )
        if self.where is not None and not isinstance(self.where, Where):
            raise DslError(f"WITH holds an attached filter node, not {type(self.where).__name__}.")

    def with_where(self, predicate: Condition) -> WithClause:
        """Return a copy whose single filter also requires the predicate."""
        combined = predicate if self.where is None else self.where.predicate & predicate
        return WithClause(
            self.expressions,
            self.distinct,
            Where(combined),
            group_by=self.group_by,
            group_all=self.group_all,
            order_by=self.order_by,
            skip=self.skip,
            limit=self.limit,
        )

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        self._emit(scope, writer)
        output = scope.closed(self.output_names())
        bare_raw = _has_bare_raw(self.expressions)
        if bare_raw:
            # The text is not parsed, so names it supplies are unknown. The names this
            # projection states stay known to later clauses.
            output = replace(output, unknown=True)
        if self.where is not None:
            if self.distinct and not bare_raw:
                # A fully structured projection states every output name, so an incoming
                # name it omits is masked. A bare raw item supplies names this build cannot
                # list, so it must not produce an omission mask of its own.
                filter_scope = output.with_masked(set(scope.visible()) - set(output.names))
            elif self.distinct:
                filter_scope = output
            else:
                carried = tuple(name for name in scope.visible() if name not in output.names)
                filter_scope = output.with_carried(carried)
            inner = writer.isolated()
            self.where.build_cypher(filter_scope, inner)
            writer.append(Indented(concat(Line(), inner.finish())))
        return output

    def localise_reads(self, scope: Scope, reads: frozenset[str]) -> Scope:
        """Return the scope unchanged: a WITH decides membership by its projection alone."""
        return scope


def _has_bare_raw(expressions: tuple[Expression, ...]) -> bool:
    """Return whether a projection item is raw text that states no name this build knows."""
    return any(isinstance(expression, RawExpression) for expression in expressions)


__all__ = ["WithClause"]
