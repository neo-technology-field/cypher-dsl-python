"""The name, label and property map a node or relationship pattern carries."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from cypher_dsl.fragment import Name

if TYPE_CHECKING:
    from cypher_dsl.expressions.labels import LabelExpression
    from cypher_dsl.expressions.values import SymbolicName
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.patterns.properties import PatternPropertySlot
    from cypher_dsl.scope import Scope


@dataclass(frozen=True, eq=False, slots=True)
class PatternDetail:
    """The name, label term and property map an element writes between its delimiters.

    An absent part writes nothing. The property map is separated from whatever precedes it by one space, so
    ``(p:Person {uid: $uid})``, ``(p {uid: $uid})`` and ``({uid: $uid})`` all render, and a labelled part alone
    writes no trailing space.
    """

    variable: SymbolicName | None
    label_expression: LabelExpression | None
    properties: PatternPropertySlot | None

    @property
    def empty(self) -> bool:
        """Return whether the element writes nothing between its delimiters."""
        return self.variable is None and self.label_expression is None and self.properties is None

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        """Write the name, the colon label and the property map in that order."""
        if self.variable is not None:
            writer.append(Name(self.variable.value))
        if self.label_expression is not None:
            writer.text(":")
            self.label_expression.build_cypher(scope, writer)
        if self.properties is not None:
            if self.variable is not None or self.label_expression is not None:
                writer.text(" ")
            properties = writer.expression()
            self.properties.build_cypher(scope, properties)
            writer.append(properties.finish())
        return scope


__all__ = ["PatternDetail"]
