"""The CREATE clause and its factory."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.clauses.base import Clause
from cypher_dsl.errors import DslError, EmptyPatternError
from cypher_dsl.fragment import WriteContext, listed
from cypher_dsl.patterns.nodes import PatternElement
from cypher_dsl.patterns.writes import require_write_pattern, write_pattern

if TYPE_CHECKING:
    from cypher_dsl.builder import Builder
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope


class CreateClause(Clause):
    """A CREATE clause holding one or more patterns.

    Every pattern is a single node or an unquantified chain. A relationship needs exactly
    one type and a direction, because the clause creates it rather than matching it. The
    clause finalises a statement.
    """

    patterns: tuple[PatternElement, ...]

    __slots__ = ("patterns",)

    def __init__(self, patterns: tuple[PatternElement, ...]) -> None:
        self.patterns = patterns
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(patterns={self.patterns!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the patterns in order."""
        return self.patterns

    def _validate(self) -> None:
        if not isinstance(self.patterns, tuple):
            raise DslError(f"CREATE patterns must be a tuple, not {type(self.patterns).__name__}.")
        if not self.patterns:
            raise EmptyPatternError("CREATE requires at least one pattern.")
        for pattern in self.patterns:
            require_write_pattern(pattern, "CREATE", allow_undirected=False)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        context = WriteContext(scope.visible())
        written = scope
        fragments = []
        for pattern in self.patterns:
            inner = writer.child(context)
            written = write_pattern(pattern, written, inner)
            fragments.append(inner.finish())
        writer.append(listed("CREATE ", fragments))
        return written

    def finalises_statement(self) -> bool:
        """Return True, because CREATE needs no RETURN."""
        return True


def create(*patterns: PatternElement) -> Builder:
    """
    Start a statement with a CREATE clause that writes each pattern.

    A written relationship needs exactly one type and a direction, because the clause
    creates it rather than matching it. ``CREATE`` finalises a statement, so no ``RETURN``
    is required.

    Example:
        >>> from cypher_dsl import Configuration, create, node, param
        >>> person = node("Person", name="p", properties={"email": param("email", "ada@example.com")})
        >>> create(person).build().render(Configuration(server_version="5.26")).cypher
        'CREATE (p:Person {email: $email})'
    """
    from cypher_dsl.builder import Builder

    return Builder().create(*patterns)


__all__ = ["CreateClause", "create"]
