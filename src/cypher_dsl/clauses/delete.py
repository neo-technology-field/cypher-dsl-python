"""DELETE and DETACH DELETE clauses."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.clauses.base import Clause
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.values import Variable
from cypher_dsl.fragment import listed

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherFragment, CypherWriter
    from cypher_dsl.scope import Scope


class DeleteClause(Clause):
    """A DELETE or DETACH DELETE clause holding named element references."""

    targets: tuple[Variable, ...]
    detach: bool

    __slots__ = ("targets", "detach")

    def __init__(self, targets: tuple[Variable, ...], detach: bool = False) -> None:
        self.targets = targets
        self.detach = detach
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(targets={self.targets!r}, detach={self.detach!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the targets in order."""
        return self.targets

    def _validate(self) -> None:
        if not isinstance(self.targets, tuple):
            raise DslError(f"DELETE targets must be a tuple, not {type(self.targets).__name__}.")
        if not self.targets:
            raise DslError("DELETE requires at least one target.")
        for target in self.targets:
            if not isinstance(target, Variable):
                raise DslError(
                    f"DELETE accepts named element references, not {type(target).__name__}. "
                    "Pass the named pattern or name() of the element to delete."
                )
        if not isinstance(self.detach, bool):
            raise DslError(f"DETACH DELETE is a boolean choice, not {type(self.detach).__name__}.")

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        keyword = "DETACH DELETE " if self.detach else "DELETE "
        fragments: list[CypherFragment] = []
        for target in self.targets:
            inner = writer.child()
            target.build_cypher(scope, inner)
            fragments.append(inner.finish())
        writer.append(listed(keyword, fragments))
        return scope

    def finalises_statement(self) -> bool:
        """Return True, because DELETE needs no RETURN."""
        return True


__all__ = ["DeleteClause"]
