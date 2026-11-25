"""The REMOVE clause."""

from __future__ import annotations

from typing import TYPE_CHECKING, TypeAlias

from cypher_dsl.clauses.assignments import LabelUpdate
from cypher_dsl.clauses.base import Clause
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.properties import Property, SubscriptExpression
from cypher_dsl.fragment import listed

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherFragment, CypherWriter
    from cypher_dsl.scope import Scope

RemoveTarget: TypeAlias = Property | SubscriptExpression | LabelUpdate


class RemoveClause(Clause):
    """A REMOVE clause holding property references and label updates."""

    targets: tuple[RemoveTarget, ...]

    __slots__ = ("targets",)

    def __init__(self, targets: tuple[RemoveTarget, ...]) -> None:
        self.targets = targets
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(targets={self.targets!r})"

    def _validate(self) -> None:
        if not isinstance(self.targets, tuple):
            raise DslError(f"REMOVE targets must be a tuple, not {type(self.targets).__name__}.")
        if not self.targets:
            raise DslError("REMOVE requires at least one target.")
        for target in self.targets:
            if isinstance(target, (Property, SubscriptExpression, LabelUpdate)):
                continue
            raise DslError(
                f"REMOVE accepts a property reference or a label update, not {type(target).__name__}. "
                "Use a property reference or set_labels()."
            )

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        fragments: list[CypherFragment] = []
        for target in self.targets:
            if isinstance(target, SubscriptExpression):
                writer.state.require("DYNAMIC PROPERTY WRITES", (5, 24))
            inner = writer.child()
            target.build_cypher(scope, inner)
            fragments.append(inner.finish())
        writer.append(listed("REMOVE ", fragments))
        return scope

    def finalises_statement(self) -> bool:
        """Return True, because REMOVE needs no RETURN."""
        return True


__all__ = ["RemoveClause", "RemoveTarget"]
