"""Label predicates in expression positions.

The colon form renders ``element:labels`` and every supported release parses it. The
``IS [NOT] LABELED`` form requires Neo4j 2026.04 and Cypher 25. A dynamic label term in
a colon predicate raises that form's floor to Neo4j 2025.07 and Cypher 25.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import (
    Expression,
    NamedExpression,
    Precedence,
    require_operand,
    write_operand,
)
from cypher_dsl.expressions.labels import (
    ColonConjunction,
    LabelConjunction,
    LabelDisjunction,
    LabelExpression,
    LabelNegation,
    contains_dynamic_label,
    label,
)
from cypher_dsl.expressions.operators import Condition
from cypher_dsl.fragment import Text

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope


def _element_expression(element: object) -> Expression:
    """Turn a named pattern or expression into the operand a label predicate tests."""
    if isinstance(element, NamedExpression):
        return require_operand(element.as_expression())
    if isinstance(element, Expression):
        return require_operand(element)
    raise DslError(
        "A label predicate tests a node or a relationship, "
        f"not {type(element).__name__}. Pass a named pattern or an expression."
    )


def _labels_term(labels: object) -> LabelExpression:
    """Turn one name or an existing label expression into a label term."""
    if isinstance(labels, str):
        return label(labels)
    if isinstance(labels, LabelExpression):
        _reject_colon_conjunction(labels)
        return labels
    raise DslError(f"Labels must be a name or a label expression, not {type(labels).__name__}.")


def _reject_colon_conjunction(expression: LabelExpression) -> None:
    """Reject a colon list anywhere in a predicate's label expression."""
    if isinstance(expression, ColonConjunction):
        raise DslError(
            "A label predicate has no colon list. A colon list belongs only to a whole node label; "
            "combine predicate terms with &, | or !."
        )
    if isinstance(expression, (LabelConjunction, LabelDisjunction)):
        _reject_colon_conjunction(expression.left)
        _reject_colon_conjunction(expression.right)
    elif isinstance(expression, LabelNegation):
        _reject_colon_conjunction(expression.operand)


class HasLabel(Condition):
    """The colon form of a label predicate."""

    operand: Expression
    labels: LabelExpression
    _dynamic: bool

    __slots__ = ("operand", "labels", "_dynamic")

    def __init__(self, operand: Expression, labels: LabelExpression) -> None:
        self.operand = operand
        self.labels = labels
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(operand={self.operand!r}, labels={self.labels!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the operand, then the label expression."""
        return (self.operand, self.labels)

    def _validate(self) -> None:
        require_operand(self.operand)
        if not isinstance(self.labels, LabelExpression):
            raise DslError(f"A label predicate holds a label expression, not {type(self.labels).__name__}.")
        _reject_colon_conjunction(self.labels)
        self._dynamic = contains_dynamic_label(self.labels)

    @property
    def precedence(self) -> Precedence:
        return Precedence.COMPARISON

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        if self._dynamic:
            writer.state.require("DYNAMIC LABEL PREDICATES", (2025, 7), "CYPHER 25")
        write_operand(self.operand, Precedence.ATOM, False, scope, writer)
        writer.append(Text(":"))
        self.labels.build_cypher(scope, writer)
        return scope


class IsLabeled(Condition):
    """The ``IS [NOT] LABELED`` form of a label predicate."""

    operand: Expression
    labels: LabelExpression
    negated: bool

    __slots__ = ("operand", "labels", "negated")

    def __init__(self, operand: Expression, labels: LabelExpression, negated: bool = False) -> None:
        self.operand = operand
        self.labels = labels
        self.negated = negated
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(operand={self.operand!r}, labels={self.labels!r}, negated={self.negated!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the operand, then the label expression."""
        return (self.operand, self.labels)

    def _validate(self) -> None:
        require_operand(self.operand)
        if not isinstance(self.labels, LabelExpression):
            raise DslError(f"A label predicate holds a label expression, not {type(self.labels).__name__}.")
        _reject_colon_conjunction(self.labels)
        if not isinstance(self.negated, bool):
            raise DslError(f"negated is a boolean choice, not {type(self.negated).__name__}.")

    @property
    def precedence(self) -> Precedence:
        return Precedence.COMPARISON

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        writer.state.require("IS LABELED", (2026, 4), "CYPHER 25")
        write_operand(self.operand, Precedence.ATOM, False, scope, writer)
        operator = "IS NOT LABELED" if self.negated else "IS LABELED"
        writer.append(Text(f" {operator} "))
        self.labels.build_cypher(scope, writer)
        return scope


def has_label(element: NamedExpression | Expression, labels: str | LabelExpression) -> HasLabel:
    """Build the colon form of a label predicate.

    The element is a named pattern or an expression. A colon list built by ``with_labels``
    is rejected here, and a dynamic term needs Cypher 25 and Neo4j 2025.07.

    Example:
        >>> from cypher_dsl import Configuration, has_label, label, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(has_label(person, label("Manager") | label("Director")))
        >>> statement.returning(person).build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) WHERE p:Manager|Director RETURN p'
    """
    return HasLabel(_element_expression(element), _labels_term(labels))


def is_labeled(element: NamedExpression | Expression, labels: str | LabelExpression) -> IsLabeled:
    """
    Build the ``IS LABELED`` form of a label predicate.

    The negated form ``IS NOT LABELED`` negates the whole expression, which differs from
    ``~`` on one term. It needs Neo4j 2026.04 and Cypher 25, so a statement that uses it
    selects the ``CYPHER 25`` prefix under `Language.AUTO`.

    Example:
        >>> from cypher_dsl import Configuration, is_labeled, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(is_labeled(person, "Employee")).returning(person)
        >>> statement.build().render(Configuration(server_version="2026.10")).cypher
        'CYPHER 25 MATCH (p:Person) WHERE p IS LABELED Employee RETURN p'
    """
    return IsLabeled(_element_expression(element), _labels_term(labels))


def is_not_labeled(element: NamedExpression | Expression, labels: str | LabelExpression) -> IsLabeled:
    """
    Build the ``IS NOT LABELED`` form of a label predicate.

    It negates the whole label expression, which differs from ``~`` on one term. A null
    operand makes the predicate null rather than true. It needs Neo4j 2026.04 and Cypher 25.

    Example:
        >>> from cypher_dsl import Configuration, is_not_labeled, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(is_not_labeled(person, "Employee")).returning(person)
        >>> statement.build().render(Configuration(server_version="2026.10")).cypher
        'CYPHER 25 MATCH (p:Person) WHERE p IS NOT LABELED Employee RETURN p'
    """
    return IsLabeled(_element_expression(element), _labels_term(labels), True)


__all__ = ["HasLabel", "IsLabeled", "has_label", "is_labeled", "is_not_labeled"]
