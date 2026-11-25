"""Path selectors that decide which paths a path pattern returns."""

from __future__ import annotations

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError

# Cypher counts a selector's paths in a signed 64-bit integer, so a count above the largest has no literal.
_MAXIMUM_COUNT = 2**63 - 1


def _require_count(value: object) -> int:
    """Return a count a path selector can hold."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise DslError(
            "A path selector count must be a positive integer. Zero selects no path; pass a count of one or more."
        )
    if value > _MAXIMUM_COUNT:
        raise DslError(
            f"A path selector count must fit a Cypher integer, at most {_MAXIMUM_COUNT}. "
            "Pass a count of one or more within that range."
        )
    return value


class PathSelector(AstNode):
    """The selection a path pattern returns, as a count, a shortest flag and a group flag."""

    count: int | None
    shortest: bool
    groups: bool
    _all_shortest: bool

    __slots__ = ("count", "shortest", "groups", "_all_shortest")

    def __init__(
        self,
        count: int | None,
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
        if self._all_shortest and (self.count != 1 or not self.shortest or not self.groups):
            raise DslError("A path selector built by all_shortest returns every shortest path group.")

    def source_text(self) -> str:
        """Return the selector in the spelling its factory chose."""
        if self._all_shortest:
            return "ALL SHORTEST"
        if self.count is None:
            return "ALL"
        if self.shortest:
            return f"SHORTEST {self.count} GROUPS" if self.groups else f"SHORTEST {self.count}"
        return f"ANY {self.count}"


def shortest(count: int, groups: bool = False) -> PathSelector:
    """
    Return the ``SHORTEST count`` selector, or ``SHORTEST count GROUPS`` when ``groups`` is set.

    ``count`` is a positive integer literal that fits a Cypher integer. A parameter count
    is not supported: the builder takes an integer, and the minimum supported release
    requires an unsigned integer literal in this position. Without ``groups`` the selector
    takes up to ``count`` paths in order of length, for each distinct pair of start and end
    nodes. With ``groups`` it takes every path in the ``count`` shortest distinct length
    groups, again for each pair.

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


def any_paths(count: int = 1) -> PathSelector:
    """
    Return the ``ANY count`` selector.

    ``count`` defaults to one. ``ANY count`` returns up to ``count`` matching paths for each
    distinct pair of start and end nodes. It states reachability: the query asks whether a
    path exists, not that the selected paths are the shortest.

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
