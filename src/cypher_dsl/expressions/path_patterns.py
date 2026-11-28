"""A relationship chain read as a boolean predicate."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.operators import Condition
from cypher_dsl.patterns.nodes import NodePattern
from cypher_dsl.patterns.relationships import RelationshipPattern

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope


class PathPatternExpression(Condition):
    """Test whether a relationship chain matches, reading names an earlier clause binds."""

    pattern: RelationshipPattern

    __slots__ = ("pattern",)

    def __init__(self, pattern: RelationshipPattern) -> None:
        self.pattern = pattern
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(pattern={self.pattern!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the pattern."""
        return (self.pattern,)

    def _validate(self) -> None:
        if not isinstance(self.pattern, (NodePattern, RelationshipPattern)):
            raise DslError(
                f"A path pattern expression takes a node or a relationship chain, not {type(self.pattern).__name__}."
            )

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        if isinstance(self.pattern, NodePattern):
            self._require_element_name(
                scope, writer, self.pattern.variable.value if self.pattern.variable is not None else None
            )
        else:
            for node in self.pattern.nodes():
                self._require_element_name(scope, writer, node.variable.value if node.variable is not None else None)
            for relationship in self.pattern.relationships:
                self._require_element_name(
                    scope, writer, relationship.variable.value if relationship.variable is not None else None
                )
        self.pattern.build_cypher(scope, writer)
        return scope

    @staticmethod
    def _require_element_name(scope: Scope, writer: CypherWriter, name: str | None) -> None:
        if name is None:
            return
        writer.read(scope, name)


def path_pattern(pattern: RelationshipPattern) -> PathPatternExpression:
    """
    Build a relationship chain as a boolean predicate.

    Every named node and relationship must already be bound at the position of the
    expression. The expression binds none of its own. An inline element predicate is
    refused; use `exists()` with a `MATCH` body for that test.

    Example:
        >>> from cypher_dsl import Configuration, match, node, path_pattern
        >>> person = node("Person", name="p")
        >>> knows = person.relationship_to(node("Person", name="q"), "KNOWS")
        >>> statement = match(person, node("Person", name="q")).where(path_pattern(knows)).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person), (q:Person) WHERE (p:Person)-[:KNOWS]->(q:Person) RETURN p'
    """
    return PathPatternExpression(pattern)


__all__ = ["PathPatternExpression", "path_pattern"]
