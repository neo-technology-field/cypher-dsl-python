"""Clause base type."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope


class Clause(AstNode):
    """A syntax node with a fixed position in a statement."""

    __slots__ = ()

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        """Write this clause under the given scope and return the scope it leaves behind."""
        raise NotImplementedError

    def finalises_statement(self) -> bool:
        """Return whether this clause can end a statement."""
        return False


__all__ = ["Clause"]
