"""The SET clause."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.clauses.assignments import Assignment, LabelUpdate, Update, update_fragments
from cypher_dsl.clauses.base import Clause
from cypher_dsl.errors import DslError
from cypher_dsl.fragment import listed

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope


class SetClause(Clause):
    """A SET clause holding property and label updates."""

    updates: tuple[Update, ...]

    __slots__ = ("updates",)

    def __init__(self, updates: tuple[Update, ...]) -> None:
        self.updates = updates
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(updates={self.updates!r})"

    def _validate(self) -> None:
        if not isinstance(self.updates, tuple):
            raise DslError(f"SET updates must be a tuple, not {type(self.updates).__name__}.")
        if not self.updates:
            raise DslError("SET requires at least one update.")
        for update in self.updates:
            if not isinstance(update, (Assignment, LabelUpdate)):
                raise DslError(f"SET accepts assignments and label updates, not {type(update).__name__}.")

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        writer.append(listed("SET ", update_fragments(self.updates, scope, writer)))
        return scope

    def finalises_statement(self) -> bool:
        """Return True, because SET needs no RETURN."""
        return True


__all__ = ["SetClause"]
