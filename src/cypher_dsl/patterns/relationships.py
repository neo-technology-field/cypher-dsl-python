"""Relationships and the chains they form."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from enum import Enum
from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError, EmptyPatternError
from cypher_dsl.expressions.base import (
    ConditionInput,
    Expression,
    ExpressionInput,
    NamedExpression,
    coerce_condition,
)
from cypher_dsl.expressions.labels import ColonConjunction, LabelExpression, LabelName
from cypher_dsl.expressions.values import SymbolicName, Variable, validate_name
from cypher_dsl.fragment import Break, Group
from cypher_dsl.patterns.detail import PatternDetail
from cypher_dsl.patterns.nodes import NodePattern, PatternElement
from cypher_dsl.patterns.properties import PatternPropertySlot, coerce_pattern_properties

if TYPE_CHECKING:
    from cypher_dsl.expressions.operators import Condition
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.patterns.quantified import QuantifiedPathPattern, Quantifier
    from cypher_dsl.scope import Scope


class RelationshipDirection(Enum):
    """Direction of a relationship, read from the pattern's left node."""

    OUTGOING = "outgoing"
    INCOMING = "incoming"
    UNDIRECTED = "undirected"


_DIRECTION_MARKS = {
    RelationshipDirection.OUTGOING: ("-", "->"),
    RelationshipDirection.INCOMING: ("<-", "-"),
    RelationshipDirection.UNDIRECTED: ("-", "-"),
}


class Relationship(AstNode):
    """One relationship between two node patterns.

    Renders the arrow and the right node; the left node is written by the chain that owns
    this relationship. The type, variable, property map and inline predicate render between
    the brackets, with the predicate after the property map. A quantifier renders after the
    arrow, outside the brackets, so a predicate repeats with its relationship.
    """

    left: NodePattern
    right: NodePattern
    direction: RelationshipDirection
    type_expression: LabelExpression | None
    variable: SymbolicName | None
    properties: PatternPropertySlot | None
    predicate: Condition | None
    quantifier: Quantifier | None

    __slots__ = ("left", "right", "direction", "type_expression", "variable", "properties", "predicate", "quantifier")

    def __init__(
        self,
        left: NodePattern,
        right: NodePattern,
        direction: RelationshipDirection,
        type_expression: LabelExpression | None = None,
        variable: SymbolicName | None = None,
        properties: PatternPropertySlot | None = None,
        quantifier: Quantifier | None = None,
        predicate: ConditionInput | None = None,
    ) -> None:
        self.left = left
        self.right = right
        self.direction = direction
        self.type_expression = type_expression
        self.variable = variable
        self.properties = properties
        self.quantifier = quantifier
        self.predicate = None if predicate is None else coerce_condition(predicate)
        self._validate()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(left={self.left!r}, right={self.right!r}, direction={self.direction!r}, "
            f"type_expression={self.type_expression!r}, variable={self.variable!r}, "
            f"properties={self.properties!r}, quantifier={self.quantifier!r}, predicate={self.predicate!r})"
        )

    def _validate(self) -> None:
        if not isinstance(self.left, NodePattern) or not isinstance(self.right, NodePattern):
            raise DslError("A relationship connects two node patterns.")
        if not isinstance(self.direction, RelationshipDirection):
            raise DslError(f"{self.direction!r} is not a relationship direction.")
        if self.type_expression is not None and not isinstance(self.type_expression, LabelExpression):
            raise DslError(
                f"A relationship type must be a label expression, not {type(self.type_expression).__name__}."
            )
        if isinstance(self.type_expression, ColonConjunction):
            raise DslError(
                "A relationship type is one name or a $() term, not a colon list. "
                "A colon list belongs only to a whole node label."
            )
        if self.quantifier is not None:
            from cypher_dsl.patterns.quantified import Quantifier

            if not isinstance(self.quantifier, Quantifier):
                raise DslError(f"A relationship quantifier must be a Quantifier, not {type(self.quantifier).__name__}.")
        if self.variable is not None:
            validate_name(self.variable.value)

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the type expression, properties, predicate, quantifier and reached node, in render order."""
        present = (self.type_expression, self.properties, self.predicate, self.quantifier, self.right)
        return tuple(child for child in present if child is not None)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        left_mark, right_mark = _DIRECTION_MARKS[self.direction]
        inner = writer.child()
        inner.text(left_mark)
        details = PatternDetail(self.variable, self.type_expression, self.properties, self.predicate)
        if not details.empty:
            brackets = inner.child()
            brackets.text("[")
            details.build_cypher(scope, brackets)
            brackets.text("]")
            inner.append(brackets.finish())
        inner.text(right_mark)
        if self.quantifier is not None:
            inner.text(self.quantifier.source_text())
        self.right.build_cypher(scope, inner)
        writer.append(inner.finish())
        return scope


class RelationshipPattern(PatternElement, NamedExpression):
    """A chain of one or more relationships, each starting where the previous one ended.

    Adjacent relationships must meet at the same node object, so build a chain by extending
    its endpoint. `as_expression` returns the last relationship's variable and rejects an
    anonymous chain. `with_predicate` adds an inline predicate to the last relationship. A
    quantified relationship in the chain binds a list, not a single relationship.
    """

    relationships: tuple[Relationship, ...]

    __slots__ = ("relationships",)

    def __init__(self, relationships: tuple[Relationship, ...]) -> None:
        self.relationships = relationships
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(relationships={self.relationships!r})"

    def _validate(self) -> None:
        if not isinstance(self.relationships, tuple):
            raise DslError(
                f"A relationship pattern holds a tuple of relationships, not {type(self.relationships).__name__}."
            )
        if not self.relationships:
            raise EmptyPatternError("A relationship pattern needs at least one relationship.")
        for relationship in self.relationships:
            if not isinstance(relationship, Relationship):
                raise DslError(
                    f"A relationship pattern holds Relationship elements, not {type(relationship).__name__}."
                )
        for previous, following in zip(self.relationships, self.relationships[1:], strict=False):
            if previous.right is not following.left:
                raise DslError(
                    "Adjacent relationships in a chain must share the same endpoint node pattern. "
                    "Extend the chain through relationship_to, relationship_from or relationship_with instead."
                )

    @property
    def start(self) -> NodePattern:
        """Return the node the chain starts from."""
        return self.relationships[0].left

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the start node once, then each relationship in the chain."""
        return (self.start, *self.relationships)

    @property
    def endpoint(self) -> NodePattern:
        """Return the node the chain currently reaches."""
        return self.relationships[-1].right

    @property
    def direction(self) -> RelationshipDirection:
        """Return the direction of the last relationship."""
        return self.relationships[-1].direction

    def nodes(self) -> tuple[NodePattern, ...]:
        """Return every node in the chain, start first and then each reached node."""
        return (self.start, *(relationship.right for relationship in self.relationships))

    def single_bindings(self) -> tuple[str, ...]:
        """Return the node names and the names of unquantified relationships."""
        return _bound_names(
            self.nodes(),
            (relationship for relationship in self.relationships if relationship.quantifier is None),
        )

    def group_bindings(self) -> tuple[str, ...]:
        """Return the names of the quantified relationships in the chain."""
        return _bound_names(
            (),
            (relationship for relationship in self.relationships if relationship.quantifier is not None),
        )

    def minimum_elements(self) -> int:
        """Return one, because a chain matches at least one relationship."""
        return 1

    def declared_names(self) -> tuple[str, ...]:
        return (*self.single_bindings(), *self.group_bindings())

    def as_expression(self) -> Expression:
        """Return the variable that represents the chain's last relationship."""
        variable = self.relationships[-1].variable
        if variable is None:
            raise DslError(
                "An anonymous relationship pattern has no variable. "
                "Give the relationship a name before using it as an expression."
            )
        return Variable(variable)

    def __getitem__(self, key: str) -> Expression:
        return self.as_expression()[key]

    def relationship_to(
        self,
        target: NodePattern,
        relationship_type: str | LabelExpression | None = None,
        name: str | None = None,
        properties: Mapping[str, ExpressionInput] | PatternPropertySlot | None = None,
        quantifier: Quantifier | None = None,
        predicate: ConditionInput | None = None,
    ) -> RelationshipPattern:
        """Extend the chain with an outgoing relationship from its current endpoint."""
        return self._extend(
            target, RelationshipDirection.OUTGOING, relationship_type, name, properties, quantifier, predicate
        )

    def relationship_from(
        self,
        target: NodePattern,
        relationship_type: str | LabelExpression | None = None,
        name: str | None = None,
        properties: Mapping[str, ExpressionInput] | PatternPropertySlot | None = None,
        quantifier: Quantifier | None = None,
        predicate: ConditionInput | None = None,
    ) -> RelationshipPattern:
        """Extend the chain with an incoming relationship from ``target``."""
        return self._extend(
            target, RelationshipDirection.INCOMING, relationship_type, name, properties, quantifier, predicate
        )

    def relationship_with(
        self,
        target: NodePattern,
        relationship_type: str | LabelExpression | None = None,
        name: str | None = None,
        properties: Mapping[str, ExpressionInput] | PatternPropertySlot | None = None,
        quantifier: Quantifier | None = None,
        predicate: ConditionInput | None = None,
    ) -> RelationshipPattern:
        """Extend the chain with an undirected relationship to ``target``."""
        return self._extend(
            target, RelationshipDirection.UNDIRECTED, relationship_type, name, properties, quantifier, predicate
        )

    def with_predicate(self, condition: ConditionInput) -> RelationshipPattern:
        """Return a copy whose last relationship also requires the given inline predicate.

        The predicate renders inside that relationship's brackets, after its type and
        property map. A second call joins the two predicates with ``AND``.
        """
        last = self.relationships[-1]
        predicate = coerce_condition(condition)
        combined = predicate if last.predicate is None else last.predicate & predicate
        updated = Relationship(
            last.left,
            last.right,
            last.direction,
            last.type_expression,
            last.variable,
            last.properties,
            last.quantifier,
            combined,
        )
        return RelationshipPattern((*self.relationships[:-1], updated))

    def quantified(self, quantifier: Quantifier, where: Condition | None = None) -> QuantifiedPathPattern:
        """Wrap the chain in a quantified path pattern."""
        from cypher_dsl.patterns.quantified import QuantifiedPathPattern

        return QuantifiedPathPattern(self, quantifier, where)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        inner = writer.child()
        self.start.build_cypher(scope, inner)
        for relationship in self.relationships:
            inner.append(Break())
            relationship.build_cypher(scope, inner)
        writer.append(Group(inner.finish()))
        return scope

    def _extend(
        self,
        target: NodePattern,
        direction: RelationshipDirection,
        relationship_type: str | LabelExpression | None,
        name: str | None,
        properties: Mapping[str, ExpressionInput] | PatternPropertySlot | None,
        quantifier: Quantifier | None,
        predicate: ConditionInput | None,
    ) -> RelationshipPattern:
        relationship = _relationship(
            self.endpoint, target, direction, relationship_type, name, properties, quantifier, predicate
        )
        return RelationshipPattern((*self.relationships, relationship))


def relationship_pattern(
    source: NodePattern,
    target: NodePattern,
    direction: RelationshipDirection,
    relationship_type: str | LabelExpression | None = None,
    name: str | None = None,
    properties: Mapping[str, ExpressionInput] | PatternPropertySlot | None = None,
    quantifier: Quantifier | None = None,
    predicate: ConditionInput | None = None,
) -> RelationshipPattern:
    """
    Build a single-relationship pattern between two node patterns.

    The function form of the ``relationship_to``, ``relationship_from`` and
    ``relationship_with`` methods. ``direction`` decides the arrow, which those methods fix
    for you, so this factory suits a direction that is data. ``relationship_type``,
    ``name``, ``properties``, ``quantifier`` and ``predicate`` mean the same as on those
    methods.

    Example:
        >>> from cypher_dsl import Configuration, RelationshipDirection, match, name, node, relationship_pattern
        >>> acted_in = relationship_pattern(
        ...     node("Person", name="p"),
        ...     node("Movie", name="m"),
        ...     RelationshipDirection.OUTGOING,
        ...     "ACTED_IN",
        ...     name="r",
        ... )
        >>> match(acted_in).returning(name("p")).build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person)-[r:ACTED_IN]->(m:Movie) RETURN p'
    """
    if not isinstance(source, NodePattern):
        raise DslError(f"A relationship endpoint must be a node pattern, not {type(source).__name__}.")
    if not isinstance(target, NodePattern):
        raise DslError(f"A relationship endpoint must be a node pattern, not {type(target).__name__}.")
    relationship = _relationship(source, target, direction, relationship_type, name, properties, quantifier, predicate)
    return RelationshipPattern((relationship,))


def _bound_names(nodes: tuple[NodePattern, ...], relationships: Iterable[Relationship]) -> tuple[str, ...]:
    names = [node.variable.value for node in nodes if node.variable is not None]
    names.extend(relationship.variable.value for relationship in relationships if relationship.variable is not None)
    return tuple(names)


def _coerce_type_expression(relationship_type: str | LabelExpression | None) -> LabelExpression | None:
    if relationship_type is None or isinstance(relationship_type, LabelExpression):
        return relationship_type
    if not isinstance(relationship_type, str):
        raise DslError(
            f"A relationship type must be a string or a label expression, not {type(relationship_type).__name__}."
        )
    return LabelName(SymbolicName(relationship_type))


def _relationship(
    source: NodePattern,
    target: NodePattern,
    direction: RelationshipDirection,
    relationship_type: str | LabelExpression | None,
    name: str | None,
    properties: Mapping[str, ExpressionInput] | PatternPropertySlot | None,
    quantifier: Quantifier | None,
    predicate: ConditionInput | None,
) -> Relationship:
    return Relationship(
        left=source,
        right=target,
        direction=direction,
        type_expression=_coerce_type_expression(relationship_type),
        variable=None if name is None else SymbolicName(name),
        properties=coerce_pattern_properties(properties),
        quantifier=quantifier,
        predicate=predicate,
    )


__all__ = [
    "Relationship",
    "RelationshipDirection",
    "RelationshipPattern",
    "relationship_pattern",
]
