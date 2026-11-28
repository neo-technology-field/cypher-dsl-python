"""Node patterns and the pattern element contract."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import (
    ConditionInput,
    Expression,
    ExpressionInput,
    NamedExpression,
    coerce_condition,
)
from cypher_dsl.expressions.labels import (
    ColonConjunction,
    DynamicLabel,
    LabelExpression,
    LabelName,
)
from cypher_dsl.expressions.values import Parameter, SymbolicName, Variable, validate_name
from cypher_dsl.fragment import Name
from cypher_dsl.patterns.detail import PatternDetail
from cypher_dsl.patterns.properties import (
    PatternProperties,
    PatternPropertySlot,
    coerce_pattern_properties,
)

if TYPE_CHECKING:
    from cypher_dsl.expressions.operators import Condition
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.patterns.quantified import Quantifier
    from cypher_dsl.patterns.relationships import RelationshipPattern
    from cypher_dsl.scope import Scope


class PatternElement(AstNode):
    """Base for an element that can stand in a graph pattern."""

    __slots__ = ()

    def declared_names(self) -> tuple[str, ...]:
        """Return the names this element declares, in syntax order."""
        return ()

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        """Write this element under the given scope."""
        raise NotImplementedError


class NodePattern(PatternElement, NamedExpression):
    """
    A node pattern with an optional label expression, variable, property map and predicate.

    An absent label expression writes no colon, so `(p)` and `()` are both node patterns.
    The inline predicate renders after the label and property map, inside the parentheses,
    and is applied while the pattern matches. `with_predicate` adds one to an existing
    pattern. `as_expression` returns the variable and rejects an anonymous pattern, because
    there is no name to reference. In a write clause the pattern renders a bare reference
    when its name is already visible or earlier in the same graph pattern, and a
    declaration with its labels and properties otherwise.
    """

    label_expression: LabelExpression | None
    variable: SymbolicName | None
    properties: PatternPropertySlot | None
    predicate: Condition | None

    __slots__ = ("label_expression", "variable", "properties", "predicate")

    def __init__(
        self,
        label_expression: LabelExpression | None,
        variable: SymbolicName | None = None,
        properties: PatternPropertySlot | None = None,
        predicate: ConditionInput | None = None,
    ) -> None:
        self.label_expression = label_expression
        self.variable = variable
        self.properties = properties
        self.predicate = None if predicate is None else coerce_condition(predicate)
        self._validate()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(label_expression={self.label_expression!r}, variable={self.variable!r}, "
            f"properties={self.properties!r}, predicate={self.predicate!r})"
        )

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the label expression, the properties and the predicate, in render order."""
        return tuple(child for child in (self.label_expression, self.properties, self.predicate) if child is not None)

    def _validate(self) -> None:
        if self.label_expression is not None and not isinstance(self.label_expression, LabelExpression):
            raise DslError(
                f"A node pattern's labels must be a label expression, not {type(self.label_expression).__name__}."
            )
        if self.variable is not None:
            validate_name(self.variable.value)
        if self.properties is not None and not isinstance(self.properties, (PatternProperties, Parameter)):
            raise DslError(f"A node pattern holds explicit properties, not {type(self.properties).__name__}.")

    def declared_names(self) -> tuple[str, ...]:
        return () if self.variable is None else (self.variable.value,)

    def as_expression(self) -> Variable:
        if self.variable is None:
            raise DslError(
                "An anonymous node pattern has no variable. Give the pattern a name before using it as an expression."
            )
        return Variable(self.variable)

    def __getitem__(self, key: str | int | Expression) -> Expression:
        return self.as_expression()[key]

    def with_labels(self, *labels: str | DynamicLabel) -> NodePattern:
        """Return a copy with the given labels appended as a colon list."""
        if not labels:
            raise DslError("with_labels requires at least one label.")
        existing = self.label_expression
        terms: list[LabelName | DynamicLabel] = []
        names: list[str] = []
        if isinstance(existing, DynamicLabel):
            terms = [existing]
        elif isinstance(existing, LabelName):
            terms = [existing]
            names = [existing.name.value]
        elif isinstance(existing, ColonConjunction):
            terms = list(existing.terms)
            names = [term.name.value for term in existing.terms if isinstance(term, LabelName)]
        elif existing is not None:
            raise DslError(
                "with_labels extends label names and $() terms. Combine a label expression with & or | instead."
            )
        for label in labels:
            if isinstance(label, DynamicLabel):
                terms.append(label)
                continue
            if not isinstance(label, str):
                raise DslError(
                    f"with_labels holds label names and $() terms, not {type(label).__name__}. "
                    "Combine a label expression with & or | instead."
                )
            validate_name(label)
            if label not in names:
                names.append(label)
                terms.append(LabelName(SymbolicName(label)))
        label_expression: LabelExpression = terms[0] if len(terms) == 1 else ColonConjunction(tuple(terms))
        return NodePattern(label_expression, self.variable, self.properties, self.predicate)

    def with_predicate(self, condition: ConditionInput) -> NodePattern:
        """Return a copy that also requires the given inline predicate.

        The predicate renders inside the parentheses, after the label and property map. A
        second call joins the two predicates with ``AND``.
        """
        predicate = coerce_condition(condition)
        combined = predicate if self.predicate is None else self.predicate & predicate
        return NodePattern(self.label_expression, self.variable, self.properties, combined)

    def single_bindings(self) -> tuple[str, ...]:
        """Return the node's variable name, or nothing when it is anonymous."""
        return self.declared_names()

    def minimum_elements(self) -> int:
        """Return one, because a node pattern matches exactly one node."""
        return 1

    def relationship_to(
        self,
        target: NodePattern,
        relationship_type: str | LabelExpression | None = None,
        name: str | None = None,
        properties: Mapping[str, ExpressionInput] | PatternPropertySlot | None = None,
        quantifier: Quantifier | None = None,
        predicate: ConditionInput | None = None,
    ) -> RelationshipPattern:
        """Start a chain with an outgoing relationship to ``target``, optionally filtered by ``predicate``."""
        from cypher_dsl.patterns.relationships import RelationshipDirection, relationship_pattern

        return relationship_pattern(
            self, target, RelationshipDirection.OUTGOING, relationship_type, name, properties, quantifier, predicate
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
        """Start a chain with an incoming relationship from ``target``, optionally filtered by ``predicate``."""
        from cypher_dsl.patterns.relationships import RelationshipDirection, relationship_pattern

        return relationship_pattern(
            self, target, RelationshipDirection.INCOMING, relationship_type, name, properties, quantifier, predicate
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
        """Start a chain with an undirected relationship to ``target``, optionally filtered by ``predicate``."""
        from cypher_dsl.patterns.relationships import RelationshipDirection, relationship_pattern

        return relationship_pattern(
            self, target, RelationshipDirection.UNDIRECTED, relationship_type, name, properties, quantifier, predicate
        )

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        variable = self.variable
        context = writer.write_context
        inner = writer.child()
        inner.text("(")
        if variable is not None and context is not None and context.is_bound(variable.value):
            inner.append(Name(variable.value))
        else:
            PatternDetail(variable, self.label_expression, self.properties, self.predicate).build_cypher(scope, inner)
        inner.text(")")
        writer.append(inner.finish())
        if context is not None and variable is not None:
            context.bind(variable.value)
        return scope


def node(
    primary_label: str | LabelExpression | None = None,
    name: str | None = None,
    properties: Mapping[str, ExpressionInput] | PatternPropertySlot | None = None,
    predicate: ConditionInput | None = None,
) -> NodePattern:
    """
    Build a node pattern with an optional primary label and optional properties.

    `primary_label` is a label name or a label expression. Leave it out to write an
    unlabelled node, which is the form `()` or `(p)`. `name` is the variable other code
    uses, and the map is snapshotted at construction.

    `predicate` is an inline filter applied while the pattern matches. It renders after the
    label and the property map inside the parentheses. A write clause refuses it.

    In a write clause, a name that the preceding clauses bound, or that an earlier part of
    the same pattern wrote, renders as a bare reference. Every other occurrence renders its
    labels and property map. Property agreement is Neo4j's check.

    Example:
        >>> from cypher_dsl import Configuration, match, node
        >>> person = node("Person", name="p", properties={"email": "ada@example.com"})
        >>> statement = match(person).returning(person).build()
        >>> statement.render(Configuration(server_version="5.26")).cypher
        "MATCH (p:Person {email: 'ada@example.com'}) RETURN p"
    """
    if primary_label is None:
        label_expression = None
    elif isinstance(primary_label, LabelExpression):
        label_expression = primary_label
    elif isinstance(primary_label, str):
        label_expression = LabelName(SymbolicName(primary_label))
    else:
        raise DslError(
            f"A node pattern's labels must be a string or a label expression, not {type(primary_label).__name__}."
        )
    return NodePattern(
        label_expression=label_expression,
        variable=None if name is None else SymbolicName(name),
        properties=coerce_pattern_properties(properties),
        predicate=predicate,
    )


__all__ = ["NodePattern", "PatternElement", "node"]
