"""Explicit property maps inside node patterns."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, TypeAlias

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import Expression, ExpressionInput, coerce_expression, require_operand
from cypher_dsl.expressions.values import Parameter, SymbolicName, validate_name
from cypher_dsl.fragment import Name, Text, concat, join

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherFragment, CypherWriter
    from cypher_dsl.scope import Scope


class PatternProperties(AstNode):
    """An explicit property map with source order and expression values."""

    entries: tuple[tuple[SymbolicName, Expression], ...]

    __slots__ = ("entries",)

    def __init__(self, entries: tuple[tuple[SymbolicName, Expression], ...]) -> None:
        self.entries = entries
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(entries={self.entries!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the value expressions in entry order."""
        return tuple(value for _, value in self.entries)

    def _validate(self) -> None:
        if not isinstance(self.entries, tuple):
            raise DslError(f"A pattern property map holds a tuple of entries, not {type(self.entries).__name__}.")
        for entry in self.entries:
            if not isinstance(entry, tuple) or len(entry) != 2:
                raise DslError("A pattern property entry must be a tuple containing a key and value pair.")
            key, value = entry
            validate_name(key.value)
            require_operand(value)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        rendered: list[CypherFragment] = []
        for key, value in self.entries:
            inner = writer.child()
            value.build_cypher(scope, inner)
            rendered.append(concat(Name(key.value), Text(": "), inner.finish()))
        writer.append(concat(Text("{"), join(rendered, Text(", ")), Text("}")))
        return scope

    @classmethod
    def from_mapping(cls, items: Mapping[str, ExpressionInput]) -> PatternProperties:
        """Snapshot a caller's mapping into typed entries."""
        return cls(tuple((SymbolicName(key), coerce_expression(value)) for key, value in items.items()))


PatternPropertySlot: TypeAlias = PatternProperties | Parameter


def coerce_pattern_properties(
    properties: Mapping[str, ExpressionInput] | PatternPropertySlot | None,
) -> PatternPropertySlot | None:
    """Turn a caller's property argument into an explicit map or a whole-map parameter."""
    if properties is None or isinstance(properties, (PatternProperties, Parameter)):
        return properties
    if not isinstance(properties, Mapping):
        raise DslError(f"Pattern properties must be a mapping, not {type(properties).__name__}.")
    return PatternProperties.from_mapping(properties)


__all__ = ["PatternProperties", "PatternPropertySlot", "coerce_pattern_properties"]
