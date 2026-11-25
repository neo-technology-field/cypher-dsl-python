"""Property assignments and label updates shared by SET and the MERGE actions."""

from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING, TypeAlias

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import (
    Expression,
    ExpressionInput,
    NamedExpression,
    coerce_expression,
    require_operand,
)
from cypher_dsl.expressions.labels import DynamicLabel, DynamicLabelMode
from cypher_dsl.expressions.properties import Property, SubscriptExpression
from cypher_dsl.expressions.values import SymbolicName, Variable, validate_name
from cypher_dsl.fragment import Name, Text, concat

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherFragment, CypherWriter
    from cypher_dsl.scope import Scope

_REFERENCE_TARGETS = (Variable, Property, SubscriptExpression)


class UpdateKind(Enum):
    """Which property update an assignment performs."""

    ASSIGN = "="
    PATCH = "+="


def _require_update_target(target: Expression, kind: UpdateKind) -> None:
    """Reject an assignment target the update form cannot write.

    ``SET n = value`` accepts a variable or a property reference. The ``+=`` form patches the
    properties of a bound element, so its left side is the binding variable itself.
    """
    if kind is UpdateKind.PATCH:
        if isinstance(target, Variable):
            return
        raise DslError(
            f"A SET += patch target must be a binding variable, not {type(target).__name__}. "
            "Patch the element's properties with the element variable."
        )
    if isinstance(target, _REFERENCE_TARGETS):
        return
    raise DslError(f"A SET assignment target must be a variable or property reference, not {type(target).__name__}.")


class Assignment(AstNode):
    """A property assignment or a patch of the properties named by a map."""

    target: Expression
    value: Expression
    kind: UpdateKind

    __slots__ = ("target", "value", "kind")

    def __init__(self, target: Expression, value: Expression, kind: UpdateKind = UpdateKind.ASSIGN) -> None:
        self.target = target
        self.value = value
        self.kind = kind
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(target={self.target!r}, value={self.value!r}, kind={self.kind!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the target, then the value."""
        return (self.target, self.value)

    def _validate(self) -> None:
        if not isinstance(self.kind, UpdateKind):
            raise DslError(f"An assignment kind is SET or +=, not {type(self.kind).__name__}.")
        require_operand(self.target)
        _require_update_target(self.target, self.kind)
        require_operand(self.value)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        """Write the target, the update operator and the value."""
        target = writer.child()
        self.target.build_cypher(scope, target)
        value = writer.child()
        self.value.build_cypher(scope, value)
        writer.append(concat(target.finish(), Text(f" {self.kind.value} "), value.finish()))
        return scope


class LabelUpdate(AstNode):
    """One or more labels added to or removed from a named element."""

    target: Variable
    labels: tuple[SymbolicName | DynamicLabel, ...]

    __slots__ = ("target", "labels")

    def __init__(self, target: Variable, labels: tuple[SymbolicName | DynamicLabel, ...]) -> None:
        self.target = target
        self.labels = labels
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(target={self.target!r}, labels={self.labels!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the target, then each dynamic label expression."""
        dynamic = (label for label in self.labels if isinstance(label, DynamicLabel))
        return (self.target, *dynamic)

    def _validate(self) -> None:
        if not isinstance(self.target, Variable):
            raise DslError(f"A label update target must be a variable, not {type(self.target).__name__}.")
        if not self.labels:
            raise DslError("A label update requires at least one label.")
        for label in self.labels:
            if isinstance(label, DynamicLabel):
                if label.mode is not DynamicLabelMode.PLAIN:
                    raise DslError(
                        "A label update writes a dynamic label with dynamic_label(), "
                        "not label_any() or label_all(). $any and $all are read forms."
                    )
                continue
            if not isinstance(label, SymbolicName):
                raise DslError(f"A label update holds label names and $() terms, not {type(label).__name__}.")
            validate_name(label.value)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        """Write the variable followed by its labels in source order."""
        target = writer.child()
        self.target.build_cypher(scope, target)
        parts = [target.finish()]
        for label in self.labels:
            parts.append(Text(":"))
            if isinstance(label, DynamicLabel):
                inner = writer.child()
                label.build_cypher(scope, inner)
                parts.append(inner.finish())
            else:
                parts.append(Name(label.value))
        writer.append(concat(*parts))
        return scope


Update: TypeAlias = Assignment | LabelUpdate


def assign(target: ExpressionInput, value: ExpressionInput) -> Assignment:
    """
    Build an assignment that uses the ``=`` update operator.

    A property reference or a dynamic subscript sets one property, and a null value
    removes it. A variable target replaces the element's property set, taking the new
    properties from the right-hand side. The DSL accepts the targets and leaves the value
    rules to Neo4j. Use ``update_properties`` to merge entries into the set instead of
    replacing it.

    Example:
        >>> from cypher_dsl import Configuration, assign, match, node, param
        >>> person = node("Person", name="p")
        >>> statement = match(person).set_(assign(person["email"], param("email", "ada@example.com")))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) SET p.email = $email'
    """
    return Assignment(coerce_expression(target), coerce_expression(value))


def update_properties(target: ExpressionInput, value: ExpressionInput) -> Assignment:
    """
    Build a patch that merges the properties of the value into the target.

    ``SET p += $changes`` adds or overwrites the map's non-null entries, removes the
    properties whose entries are null, and retains the properties the map omits. The
    target is the element variable itself, not a property reference. The signature accepts
    any expression for symmetry with ``assign``, but any other target raises `DslError`.

    Example:
        >>> from cypher_dsl import Configuration, match, node, param, update_properties
        >>> person = node("Person", name="p")
        >>> statement = match(person).set_(update_properties(person, param("changes", {"rating": 5})))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) SET p += $changes'
    """
    return Assignment(coerce_expression(target), coerce_expression(value), UpdateKind.PATCH)


def set_labels(target: NamedExpression | Variable, *labels: str | DynamicLabel) -> LabelUpdate:
    """
    Build a label update for a node, keeping the first occurrence of each label.

    The target is a node pattern or the variable that names a node. The DSL does not check
    that the variable denotes a node, so a relationship variable renders and the server
    rejects it. A repeated static label is ignored. A ``$()`` term is appended in call
    order and is never de-duplicated. ``$any()`` and ``$all()`` are refused, because only
    ``$()`` is writable.

    Example:
        >>> from cypher_dsl import Configuration, match, node, set_labels
        >>> person = node("Person", name="p")
        >>> statement = match(person).set_(set_labels(person, "Employee", "Staff"))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) SET p:Employee:Staff'
    """
    if not labels:
        raise DslError("A label update requires at least one label.")
    variable = target.as_expression() if isinstance(target, NamedExpression) else target
    if not isinstance(variable, Variable):
        raise DslError(
            f"A label update target must be a named pattern or variable, not {type(target).__name__}. "
            "Use the node pattern or name() for the element whose labels change."
        )
    ordered: dict[str, None] = {}
    terms: list[SymbolicName | DynamicLabel] = []
    for label in labels:
        if isinstance(label, DynamicLabel):
            terms.append(label)
            continue
        if not isinstance(label, str):
            raise DslError(f"A label update holds label names and $() terms, not {type(label).__name__}.")
        validate_name(label)
        if label not in ordered:
            ordered[label] = None
            terms.append(SymbolicName(label))
    return LabelUpdate(variable, tuple(terms))


def update_fragments(updates: tuple[Update, ...], scope: Scope, writer: CypherWriter) -> tuple[CypherFragment, ...]:
    """Write each update in order and return its fragments."""
    fragments: list[CypherFragment] = []
    for update in updates:
        if isinstance(update, Assignment) and isinstance(update.target, SubscriptExpression):
            writer.state.require("DYNAMIC PROPERTY WRITES", (5, 24))
        inner = writer.child()
        update.build_cypher(scope, inner)
        fragments.append(inner.finish())
    return tuple(fragments)


__all__ = [
    "Assignment",
    "LabelUpdate",
    "Update",
    "UpdateKind",
    "assign",
    "set_labels",
    "update_fragments",
    "update_properties",
]
