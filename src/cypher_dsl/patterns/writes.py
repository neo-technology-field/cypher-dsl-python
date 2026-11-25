"""Write-pattern rules and the one walk that binds their names."""

from __future__ import annotations

from collections.abc import Iterator

from cypher_dsl.errors import DslError
from cypher_dsl.expressions.labels import (
    ColonConjunction,
    DynamicLabel,
    LabelName,
    _require_plain_dynamic_label,
    contains_dynamic_label,
)
from cypher_dsl.expressions.values import Parameter
from cypher_dsl.fragment import CypherWriter
from cypher_dsl.patterns.nodes import NodePattern, PatternElement
from cypher_dsl.patterns.phrases import PathPhrase
from cypher_dsl.patterns.properties import PatternPropertySlot
from cypher_dsl.patterns.quantified import QuantifiedPathPattern
from cypher_dsl.patterns.relationships import RelationshipDirection, RelationshipPattern
from cypher_dsl.scope import Scope


def require_write_pattern(pattern: PatternElement, keyword: str, allow_undirected: bool) -> None:
    """Reject read-only syntax and a relationship the write clause cannot store."""
    if not isinstance(pattern, PatternElement):
        raise DslError(f"{keyword} accepts pattern elements, not {type(pattern).__name__}.")
    if isinstance(pattern, QuantifiedPathPattern):
        raise DslError(
            f"{keyword} does not accept a quantified path pattern. "
            "Match a variable-length path in a MATCH clause instead."
        )
    if isinstance(pattern, PathPhrase):
        raise DslError(
            f"{keyword} does not accept a path phrase. "
            "Pass a single unquantified node or chain directly, "
            "or match a quantified path in a MATCH clause."
        )
    require_writable_labels(pattern, keyword)
    if not isinstance(pattern, RelationshipPattern):
        return
    for relationship in pattern.relationships:
        if relationship.quantifier is not None:
            raise DslError(
                f"{keyword} does not accept a quantified relationship. "
                "Match a variable-length path in a MATCH clause instead."
            )
        type_expression = relationship.type_expression
        if type_expression is None:
            raise DslError(f"{keyword} relationships need exactly one relationship type.")
        if isinstance(type_expression, DynamicLabel):
            _require_plain_dynamic_label(type_expression, keyword)
        elif not isinstance(type_expression, LabelName):
            raise DslError(
                f"{keyword} accepts one plain relationship type or a $() term, not a type expression. "
                "Attach one type, or match with a type expression in a MATCH pattern."
            )
        if not allow_undirected and relationship.direction is RelationshipDirection.UNDIRECTED:
            raise DslError(
                "CREATE relationships need a direction. Use relationship_to or relationship_from "
                "instead of relationship_with."
            )


def require_writable_labels(pattern: PatternElement, keyword: str) -> None:
    """
    Reject a label expression a write clause cannot attach to a node.

    An unlabelled node writes no label, so it passes.
    """
    for node in node_patterns(pattern):
        expression = node.label_expression
        if expression is None:
            continue
        if isinstance(expression, DynamicLabel):
            _require_plain_dynamic_label(expression, keyword)
            continue
        if isinstance(expression, (LabelName, ColonConjunction)):
            continue
        raise DslError(
            f"{keyword} accepts label names or $() terms on a node, not a label expression. "
            "Attach label names or $() terms, or match with a label expression in a MATCH pattern."
        )


def reject_dynamic_colon_list(pattern: PatternElement, construct: str) -> None:
    """Reject a whole-node colon list that contains a dynamic label in a read pattern."""
    for node in node_patterns(pattern):
        if isinstance(node.label_expression, ColonConjunction) and contains_dynamic_label(node.label_expression):
            raise DslError(
                f"{construct} combines a dynamic label with & or |, not a colon list. "
                "A colon list with a dynamic term is a write form."
            )


def node_patterns(pattern: PatternElement) -> Iterator[NodePattern]:
    """Yield every node pattern in one pattern element, including nested path segments."""
    if isinstance(pattern, NodePattern):
        yield pattern
    elif isinstance(pattern, RelationshipPattern):
        yield from pattern.nodes()
    elif isinstance(pattern, QuantifiedPathPattern):
        yield from node_patterns(pattern.pattern)
    elif isinstance(pattern, PathPhrase):
        for segment in pattern.segments:
            yield from node_patterns(segment)


def require_explicit_pattern_properties(pattern: PatternElement, keyword: str) -> None:
    """Reject a whole-map parameter in a pattern that reads or matches its properties."""
    for slot in _property_slots(pattern):
        if isinstance(slot, Parameter):
            raise DslError(
                f"{keyword} does not accept a whole-map parameter for pattern properties. "
                "Write the properties explicitly with a map."
            )


def write_pattern(pattern: PatternElement, scope: Scope, writer: CypherWriter) -> Scope:
    """Write one pattern, binding the names it declares; the writer advances the reference context."""
    bound = frozenset(scope.visible())
    declared = tuple(name for name in pattern.declared_names() if name not in bound)
    pattern_scope = scope.declare(declared) if declared else scope
    pattern.build_cypher(pattern_scope, writer)
    return pattern_scope


def _property_slots(pattern: PatternElement) -> Iterator[PatternPropertySlot | None]:
    if isinstance(pattern, NodePattern):
        yield pattern.properties
    elif isinstance(pattern, RelationshipPattern):
        for node in pattern.nodes():
            yield node.properties
        for relationship in pattern.relationships:
            yield relationship.properties
    elif isinstance(pattern, QuantifiedPathPattern):
        yield from _property_slots(pattern.pattern)
    elif isinstance(pattern, PathPhrase):
        for segment in pattern.segments:
            yield from _property_slots(segment)


__all__ = [
    "node_patterns",
    "reject_dynamic_colon_list",
    "require_explicit_pattern_properties",
    "require_write_pattern",
    "write_pattern",
]
