"""List and map expressions whose entries are child syntax."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import Expression, ExpressionInput, coerce_expression, require_operand
from cypher_dsl.expressions.values import SymbolicName, validate_name
from cypher_dsl.fragment import Name, Text, concat, join

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherFragment, CypherWriter
    from cypher_dsl.scope import Scope

MapEntry = tuple[SymbolicName, Expression]


class ListExpression(Expression):
    """A list whose items are expressions in rendered order."""

    items: tuple[Expression, ...]

    __slots__ = ("items",)

    def __init__(self, items: tuple[Expression, ...]) -> None:
        self.items = items
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(items={self.items!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the items in order."""
        return self.items

    def _validate(self) -> None:
        if not isinstance(self.items, tuple):
            raise DslError(f"List expression items must be a tuple, not {type(self.items).__name__}.")
        for item in self.items:
            if not isinstance(item, Expression):
                raise DslError(f"A list expression item must be an expression, not {type(item).__name__}.")
            require_operand(item)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        items: list[CypherFragment] = []
        for item in self.items:
            inner = writer.child()
            item.build_cypher(scope, inner)
            items.append(inner.finish())
        writer.append(concat(Text("["), join(items, Text(", ")), Text("]")))
        return scope


class MapExpression(Expression):
    """A map whose keys are names and whose values are expressions, in source order."""

    entries: tuple[MapEntry, ...]

    __slots__ = ("entries",)

    def __init__(self, entries: tuple[MapEntry, ...]) -> None:
        self.entries = entries
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(entries={self.entries!r})"

    def _validate(self) -> None:
        if not isinstance(self.entries, tuple):
            raise DslError(f"Map expression entries must be a tuple, not {type(self.entries).__name__}.")
        seen: set[str] = set()
        for entry in self.entries:
            if not isinstance(entry, tuple) or len(entry) != 2:
                raise DslError("A map expression entry must be a key and value pair.")
            key, value = entry
            if not isinstance(key, SymbolicName):
                raise DslError(f"A map expression key must be a name, not {type(key).__name__}.")
            validate_name(key.value)
            if key.value in seen:
                raise DslError(f"Duplicate key {key.value!r} in a map expression.")
            seen.add(key.value)
            if not isinstance(value, Expression):
                raise DslError(f"A map expression value must be an expression, not {type(value).__name__}.")
            require_operand(value)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        entries: list[CypherFragment] = []
        for key, value in self.entries:
            inner = writer.child()
            value.build_cypher(scope, inner)
            entries.append(concat(Name(key.value), Text(": "), inner.finish()))
        writer.append(concat(Text("{"), join(entries, Text(", ")), Text("}")))
        return scope

    @classmethod
    def from_mapping(cls, items: Mapping[str, ExpressionInput]) -> MapExpression:
        """Snapshot a caller's string-keyed mapping into typed entries."""
        entries: list[MapEntry] = []
        for key, value in items.items():
            if not isinstance(key, str):
                raise DslError(f"Map expression keys must be strings, not {type(key).__name__}.")
            entries.append((SymbolicName(key), coerce_expression(value)))
        return cls(tuple(entries))


def list_(*items: ExpressionInput) -> ListExpression:
    """
    Build a list expression from ordered items, allowing an empty list.

    Example:
        >>> from cypher_dsl import Configuration, list_, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).returning(list_(person["uid"], "active"))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        "MATCH (p:Person) RETURN [p.uid, 'active']"
    """
    return ListExpression(tuple(coerce_expression(item) for item in items))


def map_(items: Mapping[str, ExpressionInput]) -> MapExpression:
    """
    Build a map expression from a string-keyed mapping, allowing an empty map.

    Example:
        >>> from cypher_dsl import Configuration, map_, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).returning(map_({"uid": person["uid"], "verified": True}))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) RETURN {uid: p.uid, verified: true}'
    """
    if not isinstance(items, Mapping):
        raise DslError(f"map_ needs a string-keyed mapping, not {type(items).__name__}.")
    return MapExpression.from_mapping(items)


__all__ = ["ListExpression", "MapExpression", "list_", "map_"]
