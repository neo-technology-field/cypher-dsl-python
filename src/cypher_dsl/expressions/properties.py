"""Static property access and dynamic subscripts."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.expressions.base import Expression, Precedence, require_operand, write_operand
from cypher_dsl.expressions.values import SymbolicName, validate_name
from cypher_dsl.fragment import Name, Text, concat

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope


class Property(Expression):
    """A statically named property of another expression."""

    expression: Expression
    key: SymbolicName

    __slots__ = ("expression", "key")

    def __init__(self, expression: Expression, key: SymbolicName) -> None:
        self.expression = expression
        self.key = key
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(expression={self.expression!r}, key={self.key!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the expression."""
        return (self.expression,)

    def _validate(self) -> None:
        require_operand(self.expression)
        validate_name(self.key.value)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        inner = writer.child()
        write_operand(self.expression, Precedence.ATOM, False, scope, inner)
        writer.append(concat(inner.finish(), Text("."), Name(self.key.value)))
        return scope


class SubscriptExpression(Expression):
    """A value selected from another expression by an index or key expression."""

    expression: Expression
    key: Expression

    __slots__ = ("expression", "key")

    def __init__(self, expression: Expression, key: Expression) -> None:
        self.expression = expression
        self.key = key
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(expression={self.expression!r}, key={self.key!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the expression, then the key."""
        return (self.expression, self.key)

    def _validate(self) -> None:
        require_operand(self.expression)
        require_operand(self.key)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        base = writer.child()
        write_operand(self.expression, Precedence.ATOM, False, scope, base)
        key = writer.child()
        self.key.build_cypher(scope, key)
        writer.append(concat(base.finish(), Text("["), key.finish(), Text("]")))
        return scope


__all__ = ["Property", "SubscriptExpression"]
