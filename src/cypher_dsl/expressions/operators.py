"""Predicates, comparisons, arithmetic and boolean operations."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import (
    ConditionInput,
    Expression,
    ExpressionInput,
    Precedence,
    coerce_condition,
    coerce_expression,
    require_operand,
    write_operand,
)
from cypher_dsl.expressions.functions import Asterisk
from cypher_dsl.fragment import Text

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope

_ARITHMETIC_OPERATORS: Final = frozenset({"+", "-", "*", "/", "%"})
_CONCATENATION_OPERATORS: Final = frozenset({"||"})
_BOOLEAN_OPERATORS: Final = frozenset({"AND", "OR", "XOR"})
_BINARY_OPERATORS: Final = _ARITHMETIC_OPERATORS | _CONCATENATION_OPERATORS | _BOOLEAN_OPERATORS
_NULL_OPERATORS: Final = frozenset({"IS NULL", "IS NOT NULL"})
_STRING_PREDICATE_OPERATORS: Final = frozenset({"STARTS WITH", "ENDS WITH", "CONTAINS"})
_REGEX_OPERATORS: Final = frozenset({"=~"})
_COMPARISON_OPERATORS: Final = (
    frozenset({"=", "<>", "<", "<=", ">", ">=", "IN"})
    | _NULL_OPERATORS
    | _STRING_PREDICATE_OPERATORS
    | _REGEX_OPERATORS
)
_UNARY_OPERATORS: Final = frozenset({"NOT", "-", "+"})


class Condition(Expression):
    """Base for an expression whose value is a predicate."""

    __slots__ = ()


class Comparison(Condition):
    """A binary comparison, string predicate, regex match or null test."""

    operator: str
    left: Expression
    right: Expression | None

    __slots__ = ("operator", "left", "right")

    def __init__(self, operator: str, left: Expression, right: Expression | None = None) -> None:
        self.operator = operator
        self.left = left
        self.right = right
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(operator={self.operator!r}, left={self.left!r}, right={self.right!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the left operand, then the right operand when present."""
        present = (self.left, self.right)
        return tuple(child for child in present if child is not None)

    def _validate(self) -> None:
        if self.operator not in _COMPARISON_OPERATORS:
            raise DslError(f"{self.operator!r} is not a supported comparison operator.")
        require_operand(self.left)
        is_null_test = self.operator in _NULL_OPERATORS
        if self.right is None:
            if not is_null_test:
                raise DslError(f"{self.operator!r} needs a right operand.")
            return
        if is_null_test:
            raise DslError(f"{self.operator!r} does not take a right operand.")
        require_operand(self.right)
        if self.operator in _STRING_PREDICATE_OPERATORS | _REGEX_OPERATORS | {"IN"} and (
            isinstance(self.left, Asterisk) or isinstance(self.right, Asterisk)
        ):
            raise DslError(f"{self.operator} needs expressions on both sides, not an asterisk.")

    @property
    def precedence(self) -> Precedence:
        return Precedence.COMPARISON

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        write_operand(self.left, self.precedence, True, scope, writer)
        if self.right is None:
            writer.append(Text(f" {self.operator}"))
        else:
            writer.append(Text(f" {self.operator} "))
            write_operand(self.right, self.precedence, True, scope, writer)
        return scope


class BinaryOperation(Expression):
    """Two operands joined by an arithmetic or concatenation operator."""

    operator: str
    left: Expression
    right: Expression

    __slots__ = ("operator", "left", "right")

    def __init__(self, operator: str, left: Expression, right: Expression) -> None:
        self.operator = operator
        self.left = left
        self.right = right
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(operator={self.operator!r}, left={self.left!r}, right={self.right!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the left operand, then the right operand."""
        return (self.left, self.right)

    def _validate(self) -> None:
        if self.operator not in _BINARY_OPERATORS:
            raise DslError(f"{self.operator!r} is not a supported binary operator.")
        require_operand(self.left)
        require_operand(self.right)
        if self.operator in _BOOLEAN_OPERATORS and (
            isinstance(self.left, Asterisk) or isinstance(self.right, Asterisk)
        ):
            raise DslError(f"{self.operator} needs predicate operands, not an asterisk.")

    @property
    def precedence(self) -> Precedence:
        if self.operator == "AND":
            return Precedence.AND
        if self.operator == "OR":
            return Precedence.OR
        if self.operator == "XOR":
            return Precedence.XOR
        if self.operator in {"+", "-", "||"}:
            return Precedence.ADDITIVE
        return Precedence.MULTIPLICATIVE

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        write_operand(self.left, self.precedence, False, scope, writer)
        writer.append(Text(f" {self.operator} "))
        write_operand(self.right, self.precedence, True, scope, writer)
        return scope


class UnaryOperation(Expression):
    """An operand preceded by unary arithmetic or ``NOT``."""

    operator: str
    operand: Expression

    __slots__ = ("operator", "operand")

    def __init__(self, operator: str, operand: Expression) -> None:
        self.operator = operator
        self.operand = operand
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(operator={self.operator!r}, operand={self.operand!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the operand."""
        return (self.operand,)

    def _validate(self) -> None:
        if self.operator not in _UNARY_OPERATORS:
            raise DslError(f"{self.operator!r} is not a supported unary operator.")
        require_operand(self.operand)

    @property
    def precedence(self) -> Precedence:
        return Precedence.NOT if self.operator == "NOT" else Precedence.UNARY

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        separator = "" if self.operator in {"-", "+"} else " "
        writer.append(Text(f"{self.operator}{separator}"))
        write_operand(self.operand, self.precedence, self.operator in {"-", "+"}, scope, writer)
        return scope


class _Negation(UnaryOperation, Condition):
    """A ``NOT`` operation, which is a predicate rather than a value."""

    __slots__ = ()


class BooleanOperation(Condition):
    """Two predicates joined by ``AND``, ``OR`` or ``XOR``."""

    operator: str
    left: Condition
    right: Condition

    __slots__ = ("operator", "left", "right")

    def __init__(self, operator: str, left: Condition, right: Condition) -> None:
        self.operator = operator
        self.left = left
        self.right = right
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(operator={self.operator!r}, left={self.left!r}, right={self.right!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the left predicate, then the right predicate."""
        return (self.left, self.right)

    def _validate(self) -> None:
        if self.operator not in _BOOLEAN_OPERATORS:
            raise DslError(f"{self.operator!r} is not a logical operator. Use AND, OR or XOR.")
        for operand in (self.left, self.right):
            if not isinstance(operand, Condition):
                raise DslError(f"BooleanOperation holds predicates, not {type(operand).__name__}.")

    @property
    def precedence(self) -> Precedence:
        if self.operator == "AND":
            return Precedence.AND
        if self.operator == "OR":
            return Precedence.OR
        return Precedence.XOR

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        write_operand(self.left, self.precedence, False, scope, writer)
        writer.append(Text(f" {self.operator} "))
        write_operand(self.right, self.precedence, True, scope, writer)
        return scope


class _ConditionOperand(Condition):
    """An explicitly boolean expression used as a predicate."""

    operand: Expression

    __slots__ = ("operand",)

    def __init__(self, operand: Expression) -> None:
        self.operand = operand
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(operand={self.operand!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the operand."""
        return (self.operand,)

    def _validate(self) -> None:
        require_operand(self.operand)

    @property
    def precedence(self) -> Precedence:
        return self.operand.precedence

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        inner = writer.child()
        self.operand.build_cypher(scope, inner)
        writer.append(inner.finish())
        return scope


def comparison_operation(operator: str, left: Expression, right: ExpressionInput | None) -> Comparison:
    """Build a comparison from an operator and its operands."""
    if operator in _NULL_OPERATORS and right is None:
        return Comparison(operator, require_operand(left), None)
    return Comparison(operator, require_operand(left), coerce_expression(right))


def arithmetic_operation(operator: str, left: Expression, right: ExpressionInput) -> BinaryOperation:
    """Build an arithmetic operation from an operator and two operands."""
    return BinaryOperation(operator, require_operand(left), coerce_expression(right))


def boolean_operation(operator: str, left: ConditionInput, right: ConditionInput) -> Condition:
    """
    Join two predicates with a logical operator.

    Example:
        >>> from cypher_dsl import Configuration, boolean_operation, contains, match, node
        >>> person = node("Person", name="p")
        >>> predicate = boolean_operation("AND", contains(person["title"], "Neo"), contains(person["title"], "Matrix"))
        >>> statement = match(person).where(predicate).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        "MATCH (p:Person) WHERE p.title CONTAINS 'Neo' AND p.title CONTAINS 'Matrix' RETURN p"
    """
    normalised = operator.strip().upper()
    if normalised not in _BOOLEAN_OPERATORS:
        raise DslError(f"{operator!r} is not a logical operator. Use AND, OR or XOR.")
    return BooleanOperation(normalised, coerce_condition(left), coerce_condition(right))


def unary_operation(operator: str, operand: Expression) -> UnaryOperation:
    """Build a unary arithmetic operation."""
    if operator.strip().upper() == "NOT":
        raise DslError("Use ~ or unary_condition() to negate a condition.")
    return UnaryOperation(operator, require_operand(operand))


def unary_condition(operator: str, operand: Expression) -> Condition:
    """Negate a condition."""
    if operator.strip().upper() != "NOT":
        raise DslError(f"{operator!r} is not a logical operator. Use NOT.")
    return _Negation("NOT", require_operand(operand))


def in_(value: ExpressionInput, collection: ExpressionInput) -> Condition:
    """
    Build a membership test.

    Example:
        >>> from cypher_dsl import Configuration, in_, list_, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(in_(person["city"], list_("Berlin", "Paris"))).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        "MATCH (p:Person) WHERE p.city IN ['Berlin', 'Paris'] RETURN p"
    """
    return Comparison("IN", coerce_expression(value), coerce_expression(collection))


def starts_with(value: ExpressionInput, prefix: ExpressionInput) -> Condition:
    """
    Build a ``STARTS WITH`` string predicate.

    Example:
        >>> from cypher_dsl import Configuration, match, node, starts_with
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(starts_with(person["title"], "The")).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        "MATCH (p:Person) WHERE p.title STARTS WITH 'The' RETURN p"
    """
    return Comparison("STARTS WITH", coerce_expression(value), coerce_expression(prefix))


def ends_with(value: ExpressionInput, suffix: ExpressionInput) -> Condition:
    """
    Build an ``ENDS WITH`` string predicate.

    Example:
        >>> from cypher_dsl import Configuration, ends_with, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(ends_with(person["title"], "?")).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        "MATCH (p:Person) WHERE p.title ENDS WITH '?' RETURN p"
    """
    return Comparison("ENDS WITH", coerce_expression(value), coerce_expression(suffix))


def contains(value: ExpressionInput, substring: ExpressionInput) -> Condition:
    """
    Build a ``CONTAINS`` string predicate.

    Example:
        >>> from cypher_dsl import Configuration, contains, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(contains(person["title"], "Neo")).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        "MATCH (p:Person) WHERE p.title CONTAINS 'Neo' RETURN p"
    """
    return Comparison("CONTAINS", coerce_expression(value), coerce_expression(substring))


def matches(value: ExpressionInput, pattern: ExpressionInput) -> Condition:
    """
    Build a ``=~`` regular expression match.

    Example:
        >>> from cypher_dsl import Configuration, match, matches, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(matches(person["title"], ".*Matrix.*")).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        "MATCH (p:Person) WHERE p.title =~ '.*Matrix.*' RETURN p"
    """
    return Comparison("=~", coerce_expression(value), coerce_expression(pattern))


def concat(left: ExpressionInput, right: ExpressionInput) -> BinaryOperation:
    """
    Build a ``||`` concatenation. Both operands are strings, or both are lists.

    Example:
        >>> from cypher_dsl import Configuration, concat, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).returning(concat(concat(person["first"], " "), person["last"]))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        "MATCH (p:Person) RETURN p.first || ' ' || p.last"
    """
    coerced_left = coerce_expression(left)
    coerced_right = coerce_expression(right)
    if isinstance(coerced_left, Asterisk) or isinstance(coerced_right, Asterisk):
        raise DslError("CONCAT needs expressions on both sides, not an asterisk.")
    return BinaryOperation("||", coerced_left, coerced_right)


__all__ = [
    "BinaryOperation",
    "BooleanOperation",
    "Comparison",
    "Condition",
    "UnaryOperation",
    "arithmetic_operation",
    "boolean_operation",
    "comparison_operation",
    "concat",
    "contains",
    "ends_with",
    "in_",
    "matches",
    "starts_with",
    "unary_condition",
    "unary_operation",
]
