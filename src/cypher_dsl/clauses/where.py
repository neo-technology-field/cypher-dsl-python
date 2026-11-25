"""A predicate attached to the clause that owns it."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.operators import Condition
from cypher_dsl.fragment import Text, concat

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope


class Where(AstNode):
    """A predicate rendered immediately after its owning clause.

    It is not a clause in its own right: the owning `MATCH`, `WITH` or procedure call
    places it, and the builder rejects a filter with no clause to own it.
    """

    predicate: Condition

    __slots__ = ("predicate",)

    def __init__(self, predicate: Condition) -> None:
        self.predicate = predicate
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(predicate={self.predicate!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the predicate."""
        return (self.predicate,)

    def _validate(self) -> None:
        if not isinstance(self.predicate, Condition):
            raise DslError(f"WHERE holds a predicate, not {type(self.predicate).__name__}.")

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        inner = writer.child()
        self.predicate.build_cypher(scope, inner)
        writer.append(concat(Text("WHERE "), inner.finish()))
        return scope


__all__ = ["Where"]
