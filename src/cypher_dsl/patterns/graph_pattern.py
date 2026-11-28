"""A comma-separated graph pattern with a local declaration step."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError, EmptyPatternError
from cypher_dsl.fragment import Group, Indented, Line, Text, concat
from cypher_dsl.patterns.nodes import PatternElement
from cypher_dsl.patterns.phrases import PathPhrase

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope


class GraphPattern(AstNode):
    """The whole comma-separated pattern list of one matching clause."""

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
            raise DslError(f"MATCH holds a tuple of patterns, not {type(self.patterns).__name__}.")
        if not self.patterns:
            raise EmptyPatternError("MATCH requires at least one pattern.")
        for pattern in self.patterns:
            if not isinstance(pattern, PatternElement):
                raise DslError(f"MATCH accepts pattern elements, not {type(pattern).__name__}.")
        if len(self.patterns) > 1:
            for pattern in self.patterns:
                selector = pattern.selector if isinstance(pattern, PathPhrase) else None
                if selector is not None and selector.count is not None:
                    raise DslError(
                        "A selective path selector must be the only pattern of its MATCH clause. "
                        "Move the path phrase into its own clause, or select every path with all_paths()."
                    )

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        declared = tuple(dict.fromkeys(name for pattern in self.patterns for name in pattern.declared_names()))
        inner_scope = scope.declare(declared)
        fragments = []
        for pattern in self.patterns:
            inner = writer.child()
            pattern.build_cypher(inner_scope, inner)
            fragments.append(inner.finish())
        rest = concat(*(concat(Text(","), Line(), fragment) for fragment in fragments[1:]))
        writer.append(Group(concat(fragments[0], Indented(rest))))
        return scope.with_bound(declared)


__all__ = ["GraphPattern"]
