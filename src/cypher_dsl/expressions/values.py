"""Names, literals, parameters and aliased projection items."""

from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import (
    AliasedExpression,
    Expression,
    ExpressionInput,
    LiteralInput,
    SymbolicName,
    coerce_expression,
    require_operand,
)
from cypher_dsl.fragment import LiteralValue, Name, Text, concat
from cypher_dsl.literals import validate_name
from cypher_dsl.parameters import UNBOUND, FrozenValue, Unbound, freeze_value

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope


class Literal(Expression):
    """A Cypher literal whose value was frozen when the node was built."""

    value: FrozenValue

    __slots__ = ("value",)

    def __init__(self, value: FrozenValue) -> None:
        self.value = value

    def __repr__(self) -> str:
        return f"{type(self).__name__}(value={self.value!r})"

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        writer.append(LiteralValue(self.value))
        return scope


class Variable(Expression):
    """A reference to a name bound elsewhere in the statement."""

    symbol: SymbolicName

    __slots__ = ("symbol",)

    def __init__(self, symbol: SymbolicName) -> None:
        self.symbol = symbol
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(symbol={self.symbol!r})"

    def _validate(self) -> None:
        validate_name(self.symbol.value)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        writer.read(scope, self.symbol.value)
        writer.append(Name(self.symbol.value))
        return scope


class Parameter(Expression):
    """One `$name` query parameter occurrence with an optional frozen binding.

    `param("p", value)` binds the value when the parameter is built, so the statement's
    parameter dictionary carries it. `param("p")` leaves it unbound and lists the name in
    `unbound_parameters`. Either way the text renders as `$p`; the value never enters it.
    """

    symbol: SymbolicName
    binding: FrozenValue | Unbound

    __slots__ = ("symbol", "binding")

    def __init__(self, symbol: SymbolicName, binding: FrozenValue | Unbound) -> None:
        self.symbol = symbol
        self.binding = binding
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(symbol={self.symbol!r}, binding={self.binding!r})"

    def _validate(self) -> None:
        validate_name(self.symbol.value)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        writer.state.parameters.record(self.symbol.value, self.binding)
        writer.append(concat(Text("$"), Name(self.symbol.value, parameter=True)))
        return scope


def lit(value: LiteralInput) -> Literal:
    """Build a literal expression from a Python value.

    The value is snapshotted at construction, so changing the caller's container later
    does not change the text. ``bytes`` and a value outside `LiteralInput` are rejected
    with `InvalidLiteralError`; bind a value the library cannot render with `param`.

    Example:
        >>> from cypher_dsl import Configuration, lit, returning
        >>> returning(lit("p")).build().render(Configuration(server_version="5.26")).cypher
        "RETURN 'p'"
    """
    return Literal(freeze_value(value))


class SortOrder(Enum):
    """Direction attached to an ordering item."""

    ASCENDING = "ASC"
    DESCENDING = "DESC"


class SortItem(AstNode):
    """An ordering item: an expression and an explicit direction."""

    expression: Expression
    direction: SortOrder

    __slots__ = ("expression", "direction")

    def __init__(self, expression: Expression, direction: SortOrder) -> None:
        self.expression = expression
        self.direction = direction
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(expression={self.expression!r}, direction={self.direction!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the sort expression."""
        return (self.expression,)

    def _validate(self) -> None:
        from cypher_dsl.expressions.functions import Asterisk

        if isinstance(self.expression, Asterisk):
            raise DslError("ORDER BY needs a sort key, not an asterisk.")
        require_operand(self.expression)
        if not isinstance(self.direction, SortOrder):
            raise DslError(f"An ordering direction is ASC or DESC, not {type(self.direction).__name__}.")

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        inner = writer.child()
        self.expression.build_cypher(scope, inner)
        writer.append(concat(inner.finish(), Text(f" {self.direction.value}")))
        return scope


def asc(expression: ExpressionInput) -> SortItem:
    """
    Order an expression ascending.

    Example:
        >>> from cypher_dsl import Configuration, Renderer, asc, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).returning(person["display_name"]).order_by(asc(person["rating"]))
        >>> Renderer.get(Configuration(server_version="5.26")).render(statement).cypher
        'MATCH (p:Person) RETURN p.display_name ORDER BY p.rating ASC'
    """
    return SortItem(coerce_expression(expression), SortOrder.ASCENDING)


def desc(expression: ExpressionInput) -> SortItem:
    """
    Order an expression descending.

    Example:
        >>> from cypher_dsl import Configuration, Renderer, desc, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).returning(person["display_name"]).order_by(desc(person["rating"]))
        >>> Renderer.get(Configuration(server_version="5.26")).render(statement).cypher
        'MATCH (p:Person) RETURN p.display_name ORDER BY p.rating DESC'
    """
    return SortItem(coerce_expression(expression), SortOrder.DESCENDING)


def name(variable_name: str) -> Variable:
    """
    Build a variable reference from its name.

    Where the scope's names are known, the build checks this reference: ``name("p")``
    works only where ``p`` is visible. An unmasked name resolves in a scope whose names are
    unknown. A bare string in a projection is already a variable name, so use this where an
    expression is required.

    Example:
        >>> from cypher_dsl import Configuration, Renderer, match, name, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).returning(name("p")["display_name"])
        >>> Renderer.get(Configuration(server_version="5.26")).render(statement).cypher
        'MATCH (p:Person) RETURN p.display_name'
    """
    return Variable(SymbolicName(variable_name))


def param(parameter_name: str, value: object = UNBOUND) -> Parameter:
    """Build a parameter occurrence with an optional binding.

    `param(name)` leaves the value to the execution layer and reports the name under
    ``unbound_parameters``. `param(name, value)` binds it when the parameter is built: the
    value goes into the statement's parameter dictionary, not into the text. A binding is
    frozen at construction; an object the library cannot copy is kept by identity and is
    never read or rendered.

    Two different bindings for one name in one statement raise
    `ConflictingParameterError` when the statement is built.

    Example:
        >>> from cypher_dsl import Configuration, Renderer, match, node, param
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(person["email"] == param("email")).returning(person)
        >>> rendered = Renderer.get(Configuration(server_version="5.26")).render(statement)
        >>> sorted(rendered.unbound_parameters)
        ['email']
    """
    if value is UNBOUND:
        return Parameter(SymbolicName(parameter_name), UNBOUND)
    return Parameter(SymbolicName(parameter_name), freeze_value(value, allow_opaque=True))


__all__ = [
    "AliasedExpression",
    "Literal",
    "Parameter",
    "SortItem",
    "SortOrder",
    "SymbolicName",
    "Variable",
    "asc",
    "desc",
    "lit",
    "name",
    "param",
    "validate_name",
]
