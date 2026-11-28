"""Public-DSL transcriptions for the shortest path reference examples in the Cypher Manual.

The page's legacy ``shortestPath()`` example is not built, because the library expresses
shortest paths through the path selectors and does not build the function. The other example
is a quantified path pattern, which the library builds.
"""

from collections.abc import Callable

from cypher_dsl import Quantifier, Statement, any_paths, asterisk, count, match, name, node, path_phrase


def one_path_avoiding_a_relationship() -> Statement:
    """Count one path of one or two E relationships from a to b that keeps away from r."""
    a = node(name="a")
    b = node(name="b")
    direct = match(a.relationship_to(b, "E", name="r"))
    route = node("Z", name="a").relationship_to(
        node("Z", name="b"),
        "E",
        name="s",
        quantifier=Quantifier.between(1, 2),
        predicate=name("s") != name("r"),
    )
    path = path_phrase(route, variable=name("p"), selector=any_paths())
    return direct.match(path).returning(count(asterisk()).alias("c")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "patterns/reference/shortest-paths#one_path_avoiding_a_relationship": one_path_avoiding_a_relationship,
}
