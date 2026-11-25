"""Map projections that select properties and entries from a variable."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import (
    Expression,
    ExpressionInput,
    NamedExpression,
    coerce_expression,
    require_operand,
)
from cypher_dsl.expressions.collections import MapEntry
from cypher_dsl.expressions.values import SymbolicName, Variable, validate_name
from cypher_dsl.fragment import Name, Text, concat, join

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherFragment, CypherWriter
    from cypher_dsl.scope import Scope


class MapProjection(Expression):
    """Read selected properties and entries of a variable into a map."""

    variable: Variable
    properties: tuple[SymbolicName, ...]
    entries: tuple[MapEntry, ...]
    all_properties: bool

    __slots__ = ("variable", "properties", "entries", "all_properties")

    def __init__(
        self,
        variable: Variable,
        properties: tuple[SymbolicName, ...] = (),
        entries: tuple[MapEntry, ...] = (),
        all_properties: bool = False,
    ) -> None:
        self.variable = variable
        self.properties = properties
        self.entries = entries
        self.all_properties = all_properties
        self._validate()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(variable={self.variable!r}, properties={self.properties!r}, "
            f"entries={self.entries!r}, all_properties={self.all_properties!r})"
        )

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the projected variable."""
        return (self.variable,)

    def _validate(self) -> None:
        if not isinstance(self.variable, Variable):
            raise DslError(
                f"A map projection reads a variable, not {type(self.variable).__name__}. "
                "Pass a named pattern or name()."
            )
        if not isinstance(self.all_properties, bool):
            raise DslError(f"all_properties must be a bool, not {type(self.all_properties).__name__}.")
        if not isinstance(self.properties, tuple):
            raise DslError(f"Map projection properties must be a tuple, not {type(self.properties).__name__}.")
        if not isinstance(self.entries, tuple):
            raise DslError(f"Map projection entries must be a tuple, not {type(self.entries).__name__}.")
        seen: set[str] = set()
        for selector in self.properties:
            if not isinstance(selector, SymbolicName):
                raise DslError(f"A map projection property must be a name, not {type(selector).__name__}.")
            _require_new_key(selector, seen)
        for entry in self.entries:
            if not isinstance(entry, tuple) or len(entry) != 2:
                raise DslError("A map projection entry must be a key and value pair.")
            key, value = entry
            if not isinstance(key, SymbolicName):
                raise DslError(f"A map projection entry key must be a name, not {type(key).__name__}.")
            _require_new_key(key, seen)
            if not isinstance(value, Expression):
                raise DslError(f"A map projection entry value must be an expression, not {type(value).__name__}.")
            require_operand(value)
        if not self.properties and not self.entries and not self.all_properties:
            raise DslError(
                "A map projection needs at least one selector: a property name, an entry or all_properties=True."
            )

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        base = writer.child()
        self.variable.build_cypher(scope, base)
        selectors: list[CypherFragment] = []
        if self.all_properties:
            selectors.append(Text(".*"))
        for property_name in self.properties:
            selectors.append(concat(Text("."), Name(property_name.value)))
        for key, value in self.entries:
            inner = writer.child()
            value.build_cypher(scope, inner)
            selectors.append(concat(Name(key.value), Text(": "), inner.finish()))
        writer.append(concat(base.finish(), Text("{"), join(selectors, Text(", ")), Text("}")))
        return scope


def _require_new_key(key: SymbolicName, seen: set[str]) -> None:
    """Reject a selector or entry key that another selector already names."""
    validate_name(key.value)
    if key.value in seen:
        raise DslError(f"Duplicate key {key.value!r} in a map projection.")
    seen.add(key.value)


def _projection_variable(variable: Variable | NamedExpression) -> Variable:
    """Resolve a named pattern or a variable to the variable a projection reads."""
    if isinstance(variable, NamedExpression):
        reference = variable.as_expression()
    elif isinstance(variable, Expression):
        require_operand(variable)
        reference = variable
    else:
        raise DslError(
            f"A map projection reads a named node or relationship pattern or a variable, not {type(variable).__name__}."
        )
    if not isinstance(reference, Variable):
        raise DslError(
            f"A map projection reads a variable, not {type(reference).__name__}. Pass a named pattern or name()."
        )
    return reference


def map_projection(
    variable: Variable | NamedExpression,
    properties: Sequence[str] = (),
    entries: Mapping[str, ExpressionInput] | None = None,
    all_properties: bool = False,
) -> MapProjection:
    """Build a map projection from selected property names, entries and the all-properties selector.

    The base is a named pattern or a `name()` variable. At least one selector is required.
    A bare string entry value stays a literal, so a variable value needs `name` or a
    property read. Duplicate keys are rejected, and ``all_properties=True`` puts ``.*``
    before the other selectors.

    Example:
        >>> from cypher_dsl import Configuration, map_projection, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).returning(map_projection(person, properties=("uid",))).build()
        >>> statement.render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) RETURN p{.uid}'
    """
    reference = _projection_variable(variable)
    if isinstance(properties, str) or not isinstance(properties, Sequence):
        raise DslError(f"Map projection properties need a sequence of names, not {type(properties).__name__}.")
    selectors: list[SymbolicName] = []
    for property_name in properties:
        if not isinstance(property_name, str):
            raise DslError(f"A map projection property must be a string, not {type(property_name).__name__}.")
        selectors.append(SymbolicName(property_name))
    entry_nodes: list[MapEntry] = []
    if entries is not None:
        if not isinstance(entries, Mapping):
            raise DslError(f"Map projection entries need a string-keyed mapping, not {type(entries).__name__}.")
        for key, value in entries.items():
            if not isinstance(key, str):
                raise DslError(f"Map projection entry keys must be strings, not {type(key).__name__}.")
            entry_nodes.append((SymbolicName(key), coerce_expression(value)))
    return MapProjection(
        variable=reference,
        properties=tuple(selectors),
        entries=tuple(entry_nodes),
        all_properties=all_properties,
    )


__all__ = ["MapProjection", "map_projection"]
