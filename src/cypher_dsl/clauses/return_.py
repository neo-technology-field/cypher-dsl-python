"""The RETURN clause."""

from __future__ import annotations

from typing import ClassVar

from cypher_dsl.clauses.projection import ProjectionClause


class ReturnClause(ProjectionClause):
    """A projection that ends a statement and makes its columns available."""

    keyword: ClassVar[str] = "RETURN"

    __slots__ = ()

    def finalises_statement(self) -> bool:
        """Return True, because a statement may end in RETURN."""
        return True


__all__ = ["ReturnClause"]
