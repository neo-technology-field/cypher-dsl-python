"""Path selectors that decide which paths a path pattern returns."""

from __future__ import annotations

from typing import TypeAlias

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.values import Parameter
from cypher_dsl.fragment import CypherWriter
from cypher_dsl.scope import Scope

SelectorCount: TypeAlias = int | Parameter


def _require_count(value: object) -> SelectorCount:
    """Return a count a path selector can hold: a positive integer literal or a `Parameter`."""
    if isinstance(value, Parameter):
        return value
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise DslError("A path selector count must be a positive integer or a parameter built with param().")
    return value


class PathSelector(AstNode):
    """The selection a path pattern returns, as a count, a shortest flag and a group flag.

    ``count`` is a positive integer literal that fits a Cypher integer, or a `Parameter`
    built with `param()`. A parameter renders as ``$name`` and requires Neo4j 2025.06 or
    later with Cypher 25. ``None`` selects every path and pairs with neither flag.
    """

    count: SelectorCount | None
    shortest: bool
    groups: bool
    _all_shortest: bool

    __slots__ = ("count", "shortest", "groups", "_all_shortest")

    def __init__(
        self,
        count: SelectorCount | None,
        shortest: bool = False,
        groups: bool = False,
        _all_shortest: bool = False,
    ) -> None:
        self.count = count
        self.shortest = shortest
        self.groups = groups
        self._all_shortest = _all_shortest
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(count={self.count!r}, shortest={self.shortest!r}, groups={self.groups!r})"

    def _validate(self) -> None:
        if not isinstance(self.shortest, bool) or not isinstance(self.groups, bool):
            raise DslError(
                "A path selector takes True or False for shortest and groups. "
                "Use the factories shortest(), all_shortest(), any_paths() and all_paths()."
            )
        if not isinstance(self._all_shortest, bool):
            raise DslError(
                "The all-shortest spelling belongs to all_shortest(), which sets it on the value it returns. "
                "Build the value with that factory instead of passing the field."
            )
        if self.count is None:
            if self.shortest or self.groups:
                raise DslError("A path selector without a count returns every path. Build it with all_paths().")
        else:
            _require_count(self.count)
            if self.groups and not self.shortest:
                raise DslError(
                    "Only a shortest selector counts path groups. Build a count of any paths with any_paths()."
                )
        if self._all_shortest and (
            not isinstance(self.count, int) or self.count != 1 or not self.shortest or not self.groups
        ):
            raise DslError("A path selector built by all_shortest returns every shortest path group.")

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the parameter when the count is not a literal."""
        return (self.count,) if isinstance(self.count, Parameter) else ()

    def source_text(self) -> str:
        """Return the selector in its default spelling, without a target configuration."""
        writer = CypherWriter()
        self.build_cypher(Scope.root(), writer)
        return writer.finish().render()

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        """Render the selector, requiring Cypher 25 from Neo4j 2025.06 for a parameter count."""
        if self._all_shortest:
            writer.text("ALL SHORTEST")
        elif self.count is None:
            writer.text("ALL")
        else:
            writer.text("SHORTEST " if self.shortest else "ANY ")
            if isinstance(self.count, Parameter):
                writer.state.require("PARAMETERISED PATH SELECTOR", (2025, 6), "CYPHER 25")
                self.count.build_cypher(scope, writer)
            else:
                writer.text(f"{self.count}")
            if self.groups:
                writer.text(" GROUPS")
        return scope


def shortest(count: SelectorCount, groups: bool = False) -> PathSelector:
    """
    Return the ``SHORTEST count`` selector, or ``SHORTEST count GROUPS`` when ``groups`` is set.

    ``count`` is a positive integer literal that fits a Cypher integer or a `param()`
    value. A literal renders inline. A parameter renders as ``$name`` and requires Neo4j
    2025.06 or later with Cypher 25. Without ``groups`` the selector takes up to ``count``
    paths in order of length, for each distinct pair of start and end nodes. With ``groups``
    it takes every path in the ``count`` shortest distinct length groups, again for each
    pair.

    Example:
        >>> from cypher_dsl import Configuration, Quantifier, match, name, node, path_phrase, shortest
        >>> knows = node("Person", name="a").relationship_to(
        ...     node("Person"), "KNOWS", quantifier=Quantifier.one_or_more()
        ... )
        >>> statement = match(
        ...     path_phrase(knows, variable=name("p"), selector=shortest(2))
        ... ).returning(name("p")).build()
        >>> statement.render(Configuration(server_version="5.26")).cypher
        'MATCH p = SHORTEST 2 (a:Person)-[:KNOWS]->+(:Person) RETURN p'
    """
    return PathSelector(_require_count(count), True, groups)


def all_shortest() -> PathSelector:
    """
    Return the ``ALL SHORTEST`` selector.

    Every path tied for the shortest length is returned for each distinct pair of start
    and end nodes. This is the same selection as ``shortest(1, groups=True)``.

    Example:
        >>> from cypher_dsl import Configuration, Quantifier, all_shortest, match, name, node, path_phrase
        >>> knows = node("Person", name="a").relationship_to(
        ...     node("Person"), "KNOWS", quantifier=Quantifier.one_or_more()
        ... )
        >>> statement = match(
        ...     path_phrase(knows, variable=name("p"), selector=all_shortest())
        ... ).returning(name("p")).build()
        >>> statement.render(Configuration(server_version="5.26")).cypher
        'MATCH p = ALL SHORTEST (a:Person)-[:KNOWS]->+(:Person) RETURN p'
    """
    return PathSelector(1, True, True, _all_shortest=True)


def any_paths(count: SelectorCount = 1) -> PathSelector:
    """
    Return the ``ANY count`` selector.

    ``count`` defaults to one. It is a positive integer literal that fits a Cypher integer
    or a `param()` value. A literal renders inline. A parameter renders as ``$name`` and
    requires Neo4j 2025.06 or later with Cypher 25. ``ANY count`` returns up to ``count``
    matching paths for each distinct pair of start and end nodes. It states reachability:
    the query asks whether a path exists, not that the selected paths are the shortest.

    Example:
        >>> from cypher_dsl import Configuration, Quantifier, any_paths, match, name, node, path_phrase
        >>> knows = node("Person", name="a").relationship_to(
        ...     node("Person"), "KNOWS", quantifier=Quantifier.one_or_more()
        ... )
        >>> statement = match(
        ...     path_phrase(knows, variable=name("p"), selector=any_paths(3))
        ... ).returning(name("p")).build()
        >>> statement.render(Configuration(server_version="5.26")).cypher
        'MATCH p = ANY 3 (a:Person)-[:KNOWS]->+(:Person) RETURN p'
    """
    return PathSelector(_require_count(count), False, False)


def all_paths() -> PathSelector:
    """
    Return the ``ALL`` selector.

    Every path the pattern matches is returned, with no limit on the number and no
    shortest-length preference. Unlike the other selectors, ``ALL`` may share its ``MATCH``
    with other patterns.

    Example:
        >>> from cypher_dsl import Configuration, Quantifier, all_paths, match, name, node, path_phrase
        >>> knows = node("Person", name="a").relationship_to(
        ...     node("Person"), "KNOWS", quantifier=Quantifier.one_or_more()
        ... )
        >>> watched = node(name="a").relationship_to(node("Movie"), "WATCHED")
        >>> statement = match(
        ...     path_phrase(knows, variable=name("p"), selector=all_paths()), watched
        ... ).returning(name("p")).build()
        >>> statement.render(Configuration(server_version="5.26")).cypher
        'MATCH p = ALL (a:Person)-[:KNOWS]->+(:Person), (a)-[:WATCHED]->(:Movie) RETURN p'
    """
    return PathSelector(None, False, False)


__all__ = ["PathSelector", "all_paths", "all_shortest", "any_paths", "shortest"]
