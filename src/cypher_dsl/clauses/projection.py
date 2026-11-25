"""The projection body shared by WITH and RETURN."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from cypher_dsl.ast import AstNode
from cypher_dsl.clauses.base import Clause
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import Expression, require_operand
from cypher_dsl.expressions.functions import Asterisk
from cypher_dsl.expressions.values import AliasedExpression, Literal, SortItem, Variable
from cypher_dsl.fragment import Group, Indented, Line, Text, concat, join, listed

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherFragment, CypherWriter
    from cypher_dsl.scope import Scope


class ProjectionClause(Clause):
    """An ordered projection with optional DISTINCT, SKIP and LIMIT modifiers.

    A `WithClause` or `ReturnClause` is the concrete clause; this base refuses direct
    construction. A projection closes the scope it leaves: later clauses see the names its
    items state, plus an outer binding this position still owes from an enclosing import or
    a correlated name. `group_by` and `group_by_all` need Neo4j 2026.07 and Cypher 25.
    """

    keyword: ClassVar[str] = ""

    expressions: tuple[Expression, ...]
    distinct: bool
    group_by: tuple[Expression, ...]
    group_all: bool
    order_by: tuple[Expression | SortItem, ...]
    skip: Expression | None
    limit: Expression | None

    __slots__ = ("expressions", "distinct", "group_by", "group_all", "order_by", "skip", "limit")

    def __init__(
        self,
        expressions: tuple[Expression, ...],
        distinct: bool = False,
        *,
        group_by: tuple[Expression, ...] = (),
        group_all: bool = False,
        order_by: tuple[Expression | SortItem, ...] = (),
        skip: Expression | None = None,
        limit: Expression | None = None,
    ) -> None:
        self.expressions = expressions
        self.distinct = distinct
        self.group_by = group_by
        self.group_all = group_all
        self.order_by = order_by
        self.skip = skip
        self.limit = limit
        self._validate()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(expressions={self.expressions!r}, distinct={self.distinct!r}, "
            f"group_by={self.group_by!r}, group_all={self.group_all!r}, order_by={self.order_by!r}, "
            f"skip={self.skip!r}, limit={self.limit!r})"
        )

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the projected expressions, then the modifiers in render order."""
        present = (*self.expressions, *self.group_by, *self.order_by, self.skip, self.limit)
        return tuple(child for child in present if child is not None)

    def _validate(self) -> None:
        if type(self) is ProjectionClause:
            raise DslError(
                "ProjectionClause is the shared projection body. Construct a WithClause or ReturnClause instead."
            )
        if not isinstance(self.expressions, tuple):
            raise DslError(
                f"{self.keyword} requires a tuple of projection items, not {type(self.expressions).__name__}."
            )
        if not self.expressions:
            raise DslError(f"{self.keyword} requires at least one projection item.")
        for expression in self.expressions:
            if not isinstance(expression, Expression):
                raise DslError(f"A projection item must be an expression, not {type(expression).__name__}.")
        if not isinstance(self.distinct, bool):
            raise DslError(f"DISTINCT is a boolean choice, not {type(self.distinct).__name__}.")
        if not isinstance(self.group_by, tuple):
            raise DslError(f"Projection group_by must be a tuple, not {type(self.group_by).__name__}.")
        if not isinstance(self.order_by, tuple):
            raise DslError(f"Projection order_by must be a tuple, not {type(self.order_by).__name__}.")
        if not isinstance(self.group_all, bool):
            raise DslError(f"GROUP BY ALL is a boolean choice, not {type(self.group_all).__name__}.")
        if self.group_all and self.group_by:
            raise DslError("GROUP BY ALL covers every non-aggregating projection item and takes no keys.")
        require_group_keys(self.group_by)
        require_order_items(self.order_by)
        require_pagination(self.skip, "SKIP")
        require_pagination(self.limit, "LIMIT")

    def output_names(self) -> tuple[str, ...]:
        """Return the names this projection makes available to later clauses."""
        names = (explicit_output_name(expression) for expression in self.expressions)
        return tuple(name for name in names if name is not None)

    def output_groups(self, scope: Scope) -> tuple[str, ...]:
        """Return the projected names that keep a group mark through a direct reference or alias."""
        groups: list[str] = []
        for expression in self.expressions:
            if isinstance(expression, Variable) and expression.symbol.value in scope.groups:
                groups.append(expression.symbol.value)
            elif (
                isinstance(expression, AliasedExpression)
                and isinstance(expression.expression, Variable)
                and expression.expression.symbol.value in scope.groups
            ):
                groups.append(expression.alias_name.value)
        return tuple(groups)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        self._emit(scope, writer)
        return scope.closed(self.output_names(), self.output_groups(scope))

    def _emit(self, scope: Scope, writer: CypherWriter) -> None:
        self._require_no_fixed_rebinding(scope)
        head = f"{self.keyword}{' DISTINCT' if self.distinct else ''} "
        writer.append(listed(head, _expression_fragments(self.expressions, scope, writer)))
        modifier_scope = scope.with_bound(self.output_names())
        modifiers = (
            *_group_fragments(self.group_by, self.group_all, modifier_scope, writer),
            *_order_fragments(self.order_by, modifier_scope, writer),
            *_pagination_fragments(self.skip, self.limit, modifier_scope, writer),
        )
        if modifiers:
            writer.append(Indented(concat(Line(), Group(join(modifiers, Line())))))

    def _require_no_fixed_rebinding(self, scope: Scope) -> None:
        """Reject a projection that binds an imported or correlated name to another value."""
        for expression in self.expressions:
            name = explicit_output_name(expression)
            if name is None or name not in scope.outer:
                continue
            if isinstance(expression, Variable):
                continue
            if (
                isinstance(expression, AliasedExpression)
                and isinstance(expression.expression, Variable)
                and expression.expression.symbol.value == name
            ):
                continue
            raise DslError(
                f"{self.keyword} cannot rebind imported or correlated name {name!r}. "
                "Project it unchanged, or project the new value under a different name."
            )


def require_group_keys(items: tuple[Expression, ...]) -> None:
    """Reject a grouping position that cannot hold a key expression."""
    for item in items:
        if isinstance(item, Asterisk):
            raise DslError(
                "GROUP BY * is not a grouping key. Use group_by_all() to group by every non-aggregating item."
            )
        if isinstance(item, AliasedExpression):
            raise DslError("A grouping key is an expression, not an alias. Pass the alias name as the key instead.")
        if not isinstance(item, Expression):
            raise DslError(f"GROUP BY keys must be expressions, not {type(item).__name__}.")
        require_operand(item)


def require_order_items(items: tuple[Expression | SortItem, ...]) -> None:
    """Reject an ordering item that is neither a sort node nor an expression."""
    for item in items:
        if isinstance(item, SortItem):
            continue
        if isinstance(item, Asterisk):
            raise DslError("ORDER BY needs a sort key, not an asterisk.")
        if isinstance(item, AliasedExpression):
            raise DslError("An ordering item is an expression, not an alias. Order by the projected name instead.")
        if not isinstance(item, Expression):
            raise DslError(f"ORDER BY items must be expressions or sort items, not {type(item).__name__}.")
        require_operand(item)


def require_pagination(value: Expression | None, keyword: str) -> None:
    """Reject a pagination value that is not an expression or is a literal that is not an integer.

    Only a literal's type is inspected, because that is the part of the row count the syntax
    states. Its sign, and the runtime value of a parameter, a property read or any other
    expression, belong to the caller and to Neo4j.
    """
    if value is None:
        return
    if not isinstance(value, Expression):
        raise DslError(f"{keyword} needs an expression, not {type(value).__name__}.")
    require_operand(value)
    if not isinstance(value, Literal):
        return
    if isinstance(value.value, bool) or not isinstance(value.value, int):
        raise DslError(
            f"{keyword} requires an integer literal, not {type(value.value).__name__}. "
            "Bind a runtime value with param() instead."
        )


def _group_fragments(
    group_by: tuple[Expression, ...], group_all: bool, scope: Scope, writer: CypherWriter
) -> tuple[CypherFragment, ...]:
    """Write the grouping modifier this projection owns, requiring its target floor."""
    if not group_by and not group_all:
        return ()
    writer.state.require("GROUP BY", (2026, 7), "CYPHER 25")
    if group_all:
        return (Text("GROUP BY ALL"),)
    return (listed("GROUP BY ", _expression_fragments(group_by, scope, writer)),)


def _order_fragments(
    order_by: tuple[Expression | SortItem, ...], scope: Scope, writer: CypherWriter
) -> tuple[CypherFragment, ...]:
    """Write the ordering modifier this projection owns, in item order."""
    if not order_by:
        return ()
    return (listed("ORDER BY ", _expression_fragments(order_by, scope, writer)),)


def _expression_fragments(
    expressions: tuple[Expression | SortItem, ...], scope: Scope, writer: CypherWriter
) -> tuple[CypherFragment, ...]:
    """Build one fragment per expression or sort item, in order."""
    fragments: list[CypherFragment] = []
    for expression in expressions:
        inner = writer.child()
        expression.build_cypher(scope, inner)
        fragments.append(inner.finish())
    return tuple(fragments)


def _pagination_fragments(
    skip: Expression | None, limit: Expression | None, scope: Scope, writer: CypherWriter
) -> tuple[CypherFragment, ...]:
    """Write the pagination modifiers this projection owns, in rendered order."""
    modifiers: list[CypherFragment] = []
    for keyword, value in (("SKIP", skip), ("LIMIT", limit)):
        if value is None:
            continue
        inner = writer.child()
        value.build_cypher(scope, inner)
        modifiers.append(concat(Text(f"{keyword} "), inner.finish()))
    return tuple(modifiers)


def explicit_output_name(expression: Expression) -> str | None:
    """Return the column name a projection item states, or nothing when it states none."""
    if isinstance(expression, Variable):
        return expression.symbol.value
    if isinstance(expression, AliasedExpression):
        return expression.alias_name.value
    return None


__all__ = ["ProjectionClause", "explicit_output_name", "require_pagination"]
