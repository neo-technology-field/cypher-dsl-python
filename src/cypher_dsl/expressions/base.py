"""The expression contract, coercion boundary and predicate construction rules."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from enum import IntEnum
from typing import TYPE_CHECKING, ClassVar, TypeAlias, cast

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.fragment import Name, Text, concat
from cypher_dsl.literals import validate_name

if TYPE_CHECKING:
    from cypher_dsl.expressions.operators import Condition
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope


class Precedence(IntEnum):
    """Binding strength of an expression, lowest first."""

    OR = 0
    XOR = 1
    AND = 2
    NOT = 3
    COMPARISON = 4
    ADDITIVE = 5
    MULTIPLICATIVE = 6
    UNARY = 7
    ATOM = 8


class NamedExpression:
    """A syntax node with a variable reference for expression positions."""

    __slots__ = ()

    def as_expression(self) -> Expression:
        """Return the reference, rejecting a node that binds no name."""
        raise NotImplementedError


class Expression(AstNode):
    """Base for every node that can appear in an expression position."""

    __slots__ = ()

    __hash__: ClassVar[None] = None  # type: ignore[assignment]

    @property
    def precedence(self) -> Precedence:
        """Return how tightly this expression binds in its parent."""
        return Precedence.ATOM

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        """Write this expression under the given scope."""
        raise NotImplementedError

    def __bool__(self) -> bool:
        raise TypeError(
            "Cypher expressions cannot be evaluated as booleans. Build a predicate with the DSL operators instead."
        )

    def __eq__(self, other: object) -> Expression:  # type: ignore[override]
        from cypher_dsl.expressions.operators import comparison_operation

        if other is None:
            return comparison_operation("IS NULL", self, None)
        return comparison_operation("=", self, cast("ExpressionInput", other))

    def __ne__(self, other: object) -> Expression:  # type: ignore[override]
        from cypher_dsl.expressions.operators import comparison_operation

        if other is None:
            return comparison_operation("IS NOT NULL", self, None)
        return comparison_operation("<>", self, cast("ExpressionInput", other))

    def __lt__(self, other: ExpressionInput) -> Expression:
        from cypher_dsl.expressions.operators import comparison_operation

        return comparison_operation("<", self, other)

    def __le__(self, other: ExpressionInput) -> Expression:
        from cypher_dsl.expressions.operators import comparison_operation

        return comparison_operation("<=", self, other)

    def __gt__(self, other: ExpressionInput) -> Expression:
        from cypher_dsl.expressions.operators import comparison_operation

        return comparison_operation(">", self, other)

    def __ge__(self, other: ExpressionInput) -> Expression:
        from cypher_dsl.expressions.operators import comparison_operation

        return comparison_operation(">=", self, other)

    def __add__(self, other: ExpressionInput) -> Expression:
        from cypher_dsl.expressions.operators import arithmetic_operation

        return arithmetic_operation("+", self, other)

    def __radd__(self, other: ExpressionInput) -> Expression:
        from cypher_dsl.expressions.operators import arithmetic_operation

        return arithmetic_operation("+", coerce_expression(other), self)

    def __sub__(self, other: ExpressionInput) -> Expression:
        from cypher_dsl.expressions.operators import arithmetic_operation

        return arithmetic_operation("-", self, other)

    def __rsub__(self, other: ExpressionInput) -> Expression:
        from cypher_dsl.expressions.operators import arithmetic_operation

        return arithmetic_operation("-", coerce_expression(other), self)

    def __mul__(self, other: ExpressionInput) -> Expression:
        from cypher_dsl.expressions.operators import arithmetic_operation

        return arithmetic_operation("*", self, other)

    def __rmul__(self, other: ExpressionInput) -> Expression:
        from cypher_dsl.expressions.operators import arithmetic_operation

        return arithmetic_operation("*", coerce_expression(other), self)

    def __truediv__(self, other: ExpressionInput) -> Expression:
        from cypher_dsl.expressions.operators import arithmetic_operation

        return arithmetic_operation("/", self, other)

    def __rtruediv__(self, other: ExpressionInput) -> Expression:
        from cypher_dsl.expressions.operators import arithmetic_operation

        return arithmetic_operation("/", coerce_expression(other), self)

    def __mod__(self, other: ExpressionInput) -> Expression:
        from cypher_dsl.expressions.operators import arithmetic_operation

        return arithmetic_operation("%", self, other)

    def __rmod__(self, other: ExpressionInput) -> Expression:
        from cypher_dsl.expressions.operators import arithmetic_operation

        return arithmetic_operation("%", coerce_expression(other), self)

    def __neg__(self) -> Expression:
        from cypher_dsl.expressions.operators import unary_operation

        return unary_operation("-", self)

    def __pos__(self) -> Expression:
        from cypher_dsl.expressions.operators import unary_operation

        return unary_operation("+", self)

    def __invert__(self) -> Condition:
        from cypher_dsl.expressions.operators import unary_condition

        return unary_condition("NOT", self)

    def __and__(self, other: ExpressionInput) -> Condition:
        from cypher_dsl.expressions.operators import boolean_operation

        return boolean_operation("AND", self, other)

    def __or__(self, other: ExpressionInput) -> Condition:
        from cypher_dsl.expressions.operators import boolean_operation

        return boolean_operation("OR", self, other)

    def __xor__(self, other: ExpressionInput) -> Condition:
        from cypher_dsl.expressions.operators import boolean_operation

        return boolean_operation("XOR", self, other)

    def __getitem__(self, key: str | int | Expression) -> Expression:
        from cypher_dsl.expressions.properties import Property, SubscriptExpression

        if isinstance(key, str):
            return Property(self, SymbolicName(key))
        return SubscriptExpression(self, coerce_expression(key))

    def alias(self, alias: str) -> AliasedExpression:
        return AliasedExpression(expression=self, alias_name=SymbolicName(alias))


@dataclass(frozen=True, slots=True)
class SymbolicName:
    """A Cypher name used for variables, parameters, aliases and property keys."""

    value: str


class AliasedExpression(Expression):
    """An expression projected under another name."""

    expression: Expression
    alias_name: SymbolicName

    __slots__ = ("expression", "alias_name")

    def __init__(self, expression: Expression, alias_name: SymbolicName) -> None:
        self.expression = expression
        self.alias_name = alias_name
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(expression={self.expression!r}, alias_name={self.alias_name!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the aliased expression."""
        return (self.expression,)

    def _validate(self) -> None:
        require_operand(self.expression)
        validate_name(self.alias_name.value)
        if isinstance(self.expression, AliasedExpression):
            raise DslError("A projection cannot be aliased twice. Alias the underlying expression once.")

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        inner = writer.child()
        self.expression.build_cypher(scope, inner)
        writer.append(concat(inner.finish(), Text(" AS "), Name(self.alias_name.value)))
        return scope


LiteralInput: TypeAlias = (
    bool
    | int
    | float
    | str
    | bytes
    | date
    | datetime
    | time
    | timedelta
    | Sequence["LiteralInput"]
    | Mapping[str, "LiteralInput"]
    | None
)

ExpressionInput: TypeAlias = LiteralInput | Expression | NamedExpression
ProjectionInput: TypeAlias = ExpressionInput
ConditionInput: TypeAlias = ExpressionInput


def coerce_expression(value: ExpressionInput) -> Expression:
    """
    Turn a Python value or a named syntax node into an expression node.

    Example:
        >>> from cypher_dsl import Configuration, coerce_expression, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).returning(coerce_expression(person))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) RETURN p'
    """
    from cypher_dsl.expressions.values import lit

    if isinstance(value, NamedExpression):
        return require_operand(value.as_expression())
    if isinstance(value, Expression):
        return require_operand(value)
    return lit(value)


def require_operand(expression: Expression) -> Expression:
    """Reject an aliased projection where an operand is required."""
    from cypher_dsl.expressions.values import AliasedExpression

    if isinstance(expression, AliasedExpression):
        raise DslError("An alias is a projection, not an operand. Alias the finished expression instead.")
    return expression


def write_operand(
    expression: Expression, parent: Precedence, close_equal: bool, scope: Scope, writer: CypherWriter
) -> None:
    """Write one operand, grouping it at the expression boundary when its precedence requires it."""
    from cypher_dsl.fragment import Text, concat

    inner = writer.child()
    expression.build_cypher(scope, inner)
    fragment = inner.finish()
    child = expression.precedence
    if child < parent or (close_equal and child == parent):
        fragment = concat(Text("("), fragment, Text(")"))
    writer.append(fragment)


def coerce_condition(value: ConditionInput) -> Condition:
    """
    Turn a value into a predicate, rejecting a non-boolean literal or an asterisk.

    Example:
        >>> from cypher_dsl import Configuration, coerce_condition, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(coerce_condition(True)).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) WHERE true RETURN p'
    """
    from cypher_dsl.expressions.functions import Asterisk
    from cypher_dsl.expressions.operators import Condition, _ConditionOperand
    from cypher_dsl.expressions.values import Literal

    expression = coerce_expression(value)
    if isinstance(expression, Condition):
        return expression
    if isinstance(expression, Asterisk):
        raise DslError(
            "A predicate needs a boolean value, not an asterisk. Pass the expression that holds the boolean."
        )
    if isinstance(expression, Literal) and not isinstance(expression.value, bool):
        raise DslError(
            f"A predicate must be a boolean, not the literal {expression.value!r}. "
            "Use a comparison or a typed expression."
        )
    return _ConditionOperand(expression)


def condition(value: ConditionInput) -> Condition:
    """
    Treat an explicitly boolean expression as a predicate.

    Example:
        >>> from cypher_dsl import Configuration, condition, match, node, param
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(condition(param("active"))).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) WHERE $active RETURN p'
    """
    return coerce_condition(value)


__all__ = [
    "ConditionInput",
    "Expression",
    "ExpressionInput",
    "LiteralInput",
    "NamedExpression",
    "Precedence",
    "ProjectionInput",
    "coerce_condition",
    "coerce_expression",
    "condition",
    "require_operand",
]
