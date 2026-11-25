"""A comma-separated graph pattern with a local declaration step."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError, EmptyPatternError
from cypher_dsl.fragment import Group, Indented, Line, Text, concat
from cypher_dsl.patterns.nodes import PatternElement
from cypher_dsl.patterns.phrases import PathPhrase
from cypher_dsl.patterns.writes import (
    node_patterns,
    reject_dynamic_colon_list,
    require_explicit_pattern_properties,
)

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
            require_explicit_pattern_properties(pattern, "MATCH")
            reject_dynamic_colon_list(pattern, "A read pattern")
        if len(self.patterns) > 1:
            for pattern in self.patterns:
                selector = pattern.selector if isinstance(pattern, PathPhrase) else None
                if selector is not None and selector.count is not None:
                    raise DslError(
                        "A selective path selector must be the only pattern of its MATCH clause. "
                        "Move the path phrase into its own clause, or select every path with all_paths()."
                    )

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        declared, groups = self._declared_bindings(scope)
        inner_scope = scope.declare(declared).with_groups(groups)
        self._reject_bound_node_labels(scope, groups)
        fragments = []
        for pattern in self.patterns:
            inner = writer.child()
            pattern.build_cypher(inner_scope, inner)
            fragments.append(inner.finish())
        rest = concat(*(concat(Text(","), Line(), fragment) for fragment in fragments[1:]))
        writer.append(Group(concat(fragments[0], Indented(rest))))
        return scope.with_bound(declared).with_groups(groups)

    def _reject_bound_node_labels(self, scope: Scope, groups: tuple[str, ...]) -> None:
        """
        Reject a label on a node that repeats a name the clause already binds.

        The DSL treats a named node as a declaration the first time the clause names it and
        as a reference after that, or when an enclosing clause already holds the name. A
        reference states no label, so a label on one is rejected. An anonymous node and a
        group-bound name are never references and are skipped.
        """
        bound = set(scope.visible())
        group_names = frozenset(groups)
        for pattern in self.patterns:
            for node in node_patterns(pattern):
                if node.variable is None:
                    continue
                name = node.variable.value
                if name in group_names:
                    continue
                if node.label_expression is not None and name in bound:
                    raise DslError(
                        f"Node {name!r} is already bound. Use node(name={name!r}) in the pattern "
                        "and has_label() in WHERE to test its labels."
                    )
                bound.add(name)

    def _declared_bindings(self, scope: Scope) -> tuple[tuple[str, ...], tuple[str, ...]]:
        """Return the names this pattern list binds, split by each element's declared role."""
        singles: dict[str, None] = {}
        groups: dict[str, None] = {}
        for pattern in self.patterns:
            element_singles = list(pattern.declared_names())
            for name in pattern.group_names():
                if name in groups or name in singles or name in scope.groups:
                    raise DslError(
                        f"A pattern cannot declare group variable {name!r} more than once. "
                        "A group variable is a list, not a node or relationship."
                    )
                groups[name] = None
                if name in element_singles:
                    element_singles.remove(name)
            for name in element_singles:
                if name in groups or name in scope.groups:
                    raise DslError(
                        f"A pattern cannot use group variable {name!r} as a node or relationship. "
                        "A group variable is a list."
                    )
                singles.setdefault(name, None)
        return (*singles, *groups), tuple(groups)


__all__ = ["GraphPattern"]
