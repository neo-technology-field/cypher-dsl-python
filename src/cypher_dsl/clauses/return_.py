"""The RETURN clause."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from cypher_dsl.clauses.projection import ProjectionClause
from cypher_dsl.expressions.functions import Asterisk

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope


class ReturnClause(ProjectionClause):
    """A projection that ends a statement and makes its columns available."""

    keyword: ClassVar[str] = "RETURN"

    __slots__ = ()

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        """Write the projection and leave exactly the columns it projects."""
        self._emit(scope, writer)
        local = scope.with_local(writer.reads)
        return scope.exported(self._exported_names(local))

    def _has_wildcard(self) -> bool:
        """Return whether a projection item is the asterisk that projects every visible name."""
        return any(isinstance(expression, Asterisk) for expression in self.expressions)

    def _exported_names(self, scope: Scope) -> tuple[str, ...]:
        """
        Return the explicit column names, widened by the names a wildcard item exports.

        A wildcard item exports every name the current query part contributes, in
        declaration order. That is the visible names that this part does not merely read
        through a fixed enclosing binding, read from the actual build scope rather than
        guessed from the projection shape. Without a wildcard item only the explicit names
        are exported. A computed item states no name here, and Neo4j decides the implicit
        column name it produces.
        """
        explicit = self.output_names()
        if not self._has_wildcard():
            return explicit
        names = [name for name in scope.visible() if name not in scope.read_only_outer]
        names.extend(name for name in explicit if name not in names)
        return tuple(names)

    def finalises_statement(self) -> bool:
        """Return True, because a statement may end in RETURN."""
        return True


__all__ = ["ReturnClause"]
