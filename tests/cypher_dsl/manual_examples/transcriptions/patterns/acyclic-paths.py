"""Public-DSL transcriptions for the acyclic paths page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/patterns/acyclic-paths.json``; these transcriptions do not restate it. The page's
setup statement gets a transcription too, because it is an ordinary query the library builds.
"""

from collections.abc import Callable

from cypher_dsl import (
    Quantifier,
    Statement,
    count_subquery,
    create,
    fn,
    length,
    list_comprehension,
    match,
    name,
    node,
    nodes,
    path_phrase,
    unwind,
)

ROUTER_NAMES = ("a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "z")

LINK_END_POINTS = (
    ("a", "b"),
    ("a", "c"),
    ("a", "d"),
    ("c", "b"),
    ("c", "d"),
    ("b", "e"),
    ("c", "e"),
    ("d", "f"),
    ("e", "g"),
    ("f", "g"),
    ("h", "i"),
    ("h", "j"),
    ("i", "j"),
    ("i", "z"),
    ("g", "j"),
    ("g", "k"),
    ("j", "k"),
    ("j", "z"),
    ("k", "z"),
)


def setup_router_graph() -> Statement:
    """Create the router nodes and links the page queries."""
    routers = {router: node("Router", name=router, properties={"name": router.upper()}) for router in ROUTER_NAMES}
    links = (routers[start].relationship_to(routers[end], "LINK") for start, end in LINK_END_POINTS)
    return create(*routers.values(), *links).build()


def route_with_cycles() -> Statement:
    """Return the eight-hop route whose whole path visits fewer nodes than hops."""
    start = node("Router", properties={"name": "A"})
    end = node("Router", properties={"name": "Z"})
    first = node(name="l", predicate=name("l")["name"] != "Z")
    second = node(name="m", predicate=name("m")["name"] != "A")
    middle = first.relationship_with(second, "LINK").quantified(Quantifier.one_or_more())
    path = name("p")
    distinct_nodes = count_subquery(unwind(nodes(path), name("n")).returning(name("n")).distinct())
    return (
        match(path_phrase(start, middle, end, variable=path))
        .where((fn("size", nodes(path)) > distinct_nodes) & (length(path) == 8))
        .returning(list_comprehension(name("n"), nodes(path), result=name("n")["name"]).alias("routeWithCycles"))
        .order_by(length(path), path)
        .limit(1)
        .build()
    )


def paths_without_repeated_nodes() -> Statement:
    """Return the friend paths between two users whose whole path visits each node once."""
    start = node("User", name="start", properties={"id": 1})
    target = node("User", name="target")
    path = name("p")
    chain = start.relationship_to(target, "FRIEND", quantifier=Quantifier.one_or_more())
    distinct_nodes = count_subquery(unwind(nodes(path), name("n")).returning(name("n")).distinct())
    return (
        match(path_phrase(chain, variable=path))
        .where(fn("size", nodes(path)) == distinct_nodes)
        .returning(path)
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "patterns/acyclic-paths#setup_router_graph": setup_router_graph,
    "patterns/acyclic-paths#route_with_cycles": route_with_cycles,
    "patterns/acyclic-paths#paths_without_repeated_nodes": paths_without_repeated_nodes,
}
