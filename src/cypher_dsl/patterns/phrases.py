"""Path patterns built from simple and quantified segments."""

from __future__ import annotations

from typing import TYPE_CHECKING, TypeAlias

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError, EmptyPatternError
from cypher_dsl.expressions.values import Variable, validate_name
from cypher_dsl.fragment import CypherFragment, Group, Line, Name, concat
from cypher_dsl.patterns.nodes import NodePattern, PatternElement
from cypher_dsl.patterns.quantified import QuantifiedPathPattern
from cypher_dsl.patterns.relationships import RelationshipPattern
from cypher_dsl.patterns.selectors import PathSelector

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope

PathSegment: TypeAlias = NodePattern | RelationshipPattern | QuantifiedPathPattern


class PathPhrase(PatternElement):
    """One path pattern made of simple and quantified segments, with an optional name and selector.

    Two simple segments cannot sit next to each other. At least one segment must match an
    element, so a zero-lower-bound quantified segment needs a neighbour that always
    matches. The path name must be fresh, and a selector other than ``ALL`` must be the
    only pattern of its `MATCH` clause.
    """

    segments: tuple[PathSegment, ...]
    variable: Variable | None
    selector: PathSelector | None

    __slots__ = ("segments", "variable", "selector")

    def __init__(
        self,
        segments: tuple[PathSegment, ...],
        variable: Variable | None = None,
        selector: PathSelector | None = None,
    ) -> None:
        self.segments = segments
        self.variable = variable
        self.selector = selector
        self._validate()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(segments={self.segments!r}, variable={self.variable!r}, selector={self.selector!r})"
        )

    def _validate(self) -> None:
        if not isinstance(self.segments, tuple):
            raise DslError(f"Path phrase segments must be a tuple, not {type(self.segments).__name__}.")
        if not self.segments:
            raise EmptyPatternError("A path phrase needs at least one segment.")
        for segment in self.segments:
            if not isinstance(segment, (NodePattern, RelationshipPattern, QuantifiedPathPattern)):
                raise DslError(
                    "A path phrase segment must be a node pattern, a relationship chain or a "
                    f"quantified path pattern, not {type(segment).__name__}."
                )
        for left, right in zip(self.segments, self.segments[1:], strict=False):
            if not isinstance(left, QuantifiedPathPattern) and not isinstance(right, QuantifiedPathPattern):
                raise DslError(
                    "Two simple path patterns cannot sit next to each other in a path phrase. "
                    "Put them in one chain, or place a quantified path pattern between them."
                )
        if self.minimum_elements() < 1:
            raise DslError(
                "A path phrase must match at least one element. "
                "At least one segment needs a positive minimum element count; "
                "a quantified path pattern with a lower bound of zero needs another segment that always matches."
            )
        if self.variable is not None:
            if not isinstance(self.variable, Variable):
                raise DslError(
                    f"A path phrase needs a Variable as its path name, not {type(self.variable).__name__}. "
                    "Use name() for the path the pattern binds."
                )
            path_name = self.variable.symbol.value
            validate_name(path_name)
            if path_name in self.single_bindings() or path_name in self.group_bindings():
                raise DslError(
                    f"The path name {path_name!r} is already bound by the phrase's own segments "
                    "as a node, relationship or group variable. A path name is a path; use a fresh name."
                )
        if self.selector is not None and not isinstance(self.selector, PathSelector):
            raise DslError(
                f"A path phrase needs a PathSelector as its selector, not {type(self.selector).__name__}. "
                "Build one with shortest(), all_shortest(), any_paths() or all_paths()."
            )

    def single_bindings(self) -> tuple[str, ...]:
        """Return every name bound to a single node or relationship."""
        names: list[str] = []
        for segment in self.segments:
            if isinstance(segment, QuantifiedPathPattern):
                continue
            names.extend(segment.single_bindings())
        return tuple(names)

    def group_bindings(self) -> tuple[str, ...]:
        """Return every name bound to a list of nodes or relationships."""
        return tuple(name for segment in self.segments for name in segment.group_names())

    def path_bindings(self) -> tuple[str, ...]:
        """Return the path's name when the phrase binds one."""
        return () if self.variable is None else (self.variable.symbol.value,)

    def minimum_elements(self) -> int:
        """Return the sum of the segments' minimum element counts."""
        return sum(segment.minimum_elements() for segment in self.segments)

    def declared_names(self) -> tuple[str, ...]:
        return (*self.single_bindings(), *self.group_bindings(), *self.path_bindings())

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the path name, the selector and the segments, in render order."""
        present = (self.variable, self.selector, *self.segments)
        return tuple(child for child in present if child is not None)

    def group_names(self) -> tuple[str, ...]:
        return self.group_bindings()

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        inner = writer.child()
        if self.variable is not None:
            inner.append(Name(self.variable.symbol.value))
            inner.text(" = ")
        if self.selector is not None:
            inner.text(self.selector.source_text())
            inner.text(" ")
        inner.append(_segments(self.segments, scope, inner))
        writer.append(Group(inner.finish()))
        return scope


def _segments(segments: tuple[PathSegment, ...], scope: Scope, writer: CypherWriter) -> CypherFragment:
    parts: list[CypherFragment] = []
    for segment in segments:
        inner = writer.child()
        segment.build_cypher(scope, inner)
        parts.append(inner.finish())
    rest = concat(*(concat(Line(), part) for part in parts[1:]))
    return concat(parts[0], rest)


def path_phrase(
    *segments: PathSegment, variable: Variable | None = None, selector: PathSelector | None = None
) -> PathPhrase:
    """Concatenate simple and quantified path patterns into one path pattern.

    `variable` is a `name()` value, which a later clause reads as the whole path.
    `selector` chooses which matches the ``MATCH`` returns. A single segment is a path
    pattern too, so naming a plain chain uses the same call.

    Example:
        >>> from cypher_dsl import Configuration, match, name, node, path_phrase
        >>> acted = node("Person", name="a").relationship_to(node("Movie"), "ACTED_IN")
        >>> route = name("route")
        >>> statement = match(path_phrase(acted, variable=route)).returning(route).build()
        >>> statement.render(Configuration(server_version="5.26")).cypher
        'MATCH route = (a:Person)-[:ACTED_IN]->(:Movie) RETURN route'
    """
    return PathPhrase(tuple(segments), variable, selector)


__all__ = ["PathPhrase", "PathSegment", "path_phrase"]
