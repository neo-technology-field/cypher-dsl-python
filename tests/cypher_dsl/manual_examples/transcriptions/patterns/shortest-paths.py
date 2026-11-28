"""Public-DSL transcriptions for the shortest paths page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/patterns/shortest-paths.json``; these transcriptions do not restate it. The setup
statements the library can express get transcriptions too, because they are ordinary queries.
Statements carrying ``PROFILE``, ``ANY SHORTEST``, the ``shortestPath()`` function, the
legacy variable-length syntax or a schema command have no transcription, because the library
renders none of them. Two statements read a named quantified relationship inside a path
phrase, which the phrase does not bind. Three statements slice a group variable; the
library has no sliced subscript, so the transcription writes the slice with ``raw``.
"""

from collections.abc import Callable

from cypher_dsl import (
    Quantifier,
    Statement,
    all_shortest,
    asterisk,
    count,
    create,
    fn,
    length,
    list_,
    list_comprehension,
    lit,
    match,
    name,
    node,
    none,
    path_phrase,
    raw,
    shortest,
    with_,
)


def setup_station_graph() -> Statement:
    """Create the nine stations and twelve links between them that the page queries."""
    ashchurch = node("Station", name="asc", properties={"name": "Ashchurch"})
    bromsgrove = node("Station", name="bmv", properties={"name": "Bromsgrove"})
    cheltenham = node("Station", name="cnm", properties={"name": "Cheltenham Spa"})
    droitwich = node("Station", name="dtw", properties={"name": "Droitwich Spa"})
    hartlebury = node("Station", name="hby", properties={"name": "Hartlebury"})
    pershore = node("Station", name="psh", properties={"name": "Pershore"})
    parkway = node("Station", name="wop", properties={"name": "Worcestershire Parkway"})
    foregate = node("Station", name="wof", properties={"name": "Worcester Foregate Street"})
    shrub_hill = node("Station", name="wos", properties={"name": "Worcester Shrub Hill"})
    return (
        create(ashchurch, bromsgrove, cheltenham, droitwich, hartlebury, pershore, parkway, foregate, shrub_hill)
        .create(
            ashchurch.relationship_to(cheltenham, "LINK", properties={"distance": 7.25}),
            ashchurch.relationship_to(parkway, "LINK", properties={"distance": 11.29}),
            ashchurch.relationship_to(shrub_hill, "LINK", properties={"distance": 14.75}),
            bromsgrove.relationship_to(cheltenham, "LINK", properties={"distance": 31.14}),
            bromsgrove.relationship_to(droitwich, "LINK", properties={"distance": 6.16}),
            bromsgrove.relationship_to(parkway, "LINK", properties={"distance": 12.6}),
            droitwich.relationship_to(hartlebury, "LINK", properties={"distance": 5.64}),
            droitwich.relationship_to(foregate, "LINK", properties={"distance": 6.03}),
            droitwich.relationship_to(shrub_hill, "LINK", properties={"distance": 5.76}),
            pershore.relationship_to(parkway, "LINK", properties={"distance": 4.16}),
            parkway.relationship_to(shrub_hill, "LINK", properties={"distance": 3.71}),
            foregate.relationship_to(shrub_hill, "LINK", properties={"distance": 0.65}),
        )
        .build()
    )


def shortest_one_path() -> Statement:
    """Return the length of the shortest single path between two named stations."""
    shrub_hill = node("Station", name="wos")
    bromsgrove = node("Station", name="bmv")
    links = shrub_hill.relationship_with(bromsgrove, "LINK", quantifier=Quantifier.one_or_more())
    return (
        match(path_phrase(links, variable=name("p"), selector=shortest(1)))
        .where((shrub_hill["name"] == "Worcester Shrub Hill") & (bromsgrove["name"] == "Bromsgrove"))
        .returning(length(name("p")).alias("result"))
        .build()
    )


def shortest_two_paths() -> Statement:
    """Return the stations on each of the two shortest paths between two named stations."""
    shrub_hill = node("Station", name="wos")
    bromsgrove = node("Station", name="bmv")
    links = shrub_hill.relationship_with(bromsgrove, "LINK", quantifier=Quantifier.one_or_more())
    stops = list_comprehension(name("n"), fn("nodes", name("p")), result=name("n")["name"])
    return (
        match(path_phrase(links, variable=name("p"), selector=shortest(2)))
        .where((shrub_hill["name"] == "Worcester Shrub Hill") & (bromsgrove["name"] == "Bromsgrove"))
        .returning(stops.alias("stops"))
        .build()
    )


def shortest_five_paths() -> Statement:
    """Return the stations on each of the five shortest paths between two named stations."""
    shrub_hill = node("Station", name="wos")
    bromsgrove = node("Station", name="bmv")
    links = shrub_hill.relationship_with(bromsgrove, "LINK", quantifier=Quantifier.one_or_more())
    stops = list_comprehension(name("n"), fn("nodes", name("p")), result=name("n")["name"])
    return (
        match(path_phrase(links, variable=name("p"), selector=shortest(5)))
        .where((shrub_hill["name"] == "Worcester Shrub Hill") & (bromsgrove["name"] == "Bromsgrove"))
        .returning(stops.alias("stops"))
        .build()
    )


def all_shortest_paths() -> Statement:
    """Return the stations on every path tied for shortest between two named stations."""
    shrub_hill = node("Station", name="wos")
    bromsgrove = node("Station", name="bmv")
    links = shrub_hill.relationship_with(bromsgrove, "LINK", quantifier=Quantifier.one_or_more())
    stops = list_comprehension(name("n"), fn("nodes", name("p")), result=name("n")["name"])
    return (
        match(path_phrase(links, variable=name("p"), selector=all_shortest()))
        .where((shrub_hill["name"] == "Worcester Shrub Hill") & (bromsgrove["name"] == "Bromsgrove"))
        .returning(stops.alias("stops"))
        .build()
    )


def shortest_two_length_groups() -> Statement:
    """Return the stations and length of every path in the two shortest length groups."""
    shrub_hill = node("Station", name="wos")
    bromsgrove = node("Station", name="bmv")
    links = shrub_hill.relationship_with(bromsgrove, "LINK", quantifier=Quantifier.one_or_more())
    stops = list_comprehension(name("n"), fn("nodes", name("p")), result=name("n")["name"])
    return (
        match(path_phrase(links, variable=name("p"), selector=shortest(2, groups=True)))
        .where((shrub_hill["name"] == "Worcester Shrub Hill") & (bromsgrove["name"] == "Bromsgrove"))
        .returning(stops.alias("stops"), length(name("p")).alias("pathLength"))
        .build()
    )


def shortest_eight_length_groups() -> Statement:
    """Count the paths in each of the eight shortest length groups between two named stations."""
    shrub_hill = node("Station", name="wos")
    bromsgrove = node("Station", name="bmv")
    links = shrub_hill.relationship_with(bromsgrove, "LINK", quantifier=Quantifier.one_or_more())
    return (
        match(path_phrase(links, variable=name("p"), selector=shortest(8, groups=True)))
        .where((shrub_hill["name"] == "Worcester Shrub Hill") & (bromsgrove["name"] == "Bromsgrove"))
        .returning(length(name("p")).alias("pathLength"), count(asterisk()).alias("numPaths"))
        .build()
    )


def shortest_one_group_stops() -> Statement:
    """Return the stations on the shortest path through a repeated anonymous link group."""
    start = node("Station", properties={"name": "Hartlebury"})
    repeated = node().relationship_with(node(name="n")).quantified(Quantifier.one_or_more())
    end = node("Station", properties={"name": "Cheltenham Spa"})
    stops = list_comprehension(name("stop"), raw("n[..-1]"), result=name("stop")["name"])
    return match(path_phrase(start, repeated, end, selector=shortest(1))).returning(stops.alias("stops")).build()


def shortest_group_skipping_bromsgrove() -> Statement:
    """Return the stations on the shortest path that keeps Bromsgrove out of the repeated group."""
    start = node("Station", properties={"name": "Hartlebury"})
    repeated = node().relationship_with(node("Station", name="n")).quantified(Quantifier.one_or_more())
    end = node("Station", properties={"name": "Cheltenham Spa"})
    stops = list_comprehension(name("stop"), raw("n[..-1]"), result=name("stop")["name"])
    avoided = none(name("stop"), raw("n[..-1]"), where=name("stop")["name"] == "Bromsgrove")
    return (
        match(path_phrase(start, repeated, end, selector=shortest(1)))
        .where(avoided)
        .returning(stops.alias("stops"))
        .build()
    )


def shortest_group_with_inline_predicate() -> Statement:
    """Return the stations on the shortest path whose repeated node group excludes Bromsgrove."""
    start = node("Station", properties={"name": "Hartlebury"})
    repeated = (
        node()
        .relationship_with(node("Station", name="n", predicate=name("n")["name"] != "Bromsgrove"))
        .quantified(Quantifier.one_or_more())
    )
    end = node("Station", properties={"name": "Cheltenham Spa"})
    stops = list_comprehension(name("stop"), raw("n[..-1]"), result=name("stop")["name"])
    return match(path_phrase(start, repeated, end, selector=shortest(1))).returning(stops.alias("stops")).build()


def shortest_paths_to_every_station() -> Statement:
    """Return the destination and length of the shortest path from Hartlebury to every station."""
    hartlebury = node("Station", properties={"name": "Hartlebury"})
    destination = node("Station", name="b")
    links = hartlebury.relationship_with(destination, quantifier=Quantifier.one_or_more())
    return (
        match(path_phrase(links, variable=name("p"), selector=shortest(1)))
        .returning(destination["name"].alias("destination"), length(name("p")).alias("pathLength"))
        .order_by(name("pathLength"), name("destination"))
        .build()
    )


def shortest_even_length_paths_to_every_station() -> Statement:
    """Keep only the shortest paths from Hartlebury whose length is even."""
    hartlebury = node("Station", properties={"name": "Hartlebury"})
    destination = node("Station", name="b")
    links = hartlebury.relationship_with(destination, quantifier=Quantifier.one_or_more())
    return (
        match(path_phrase(links, variable=name("p"), selector=shortest(1)))
        .where(length(name("p")) % 2 == 0)
        .returning(destination["name"].alias("destination"), length(name("p")).alias("pathLength"))
        .order_by(name("pathLength"), name("destination"))
        .build()
    )


def clear_station_graph() -> Statement:
    """Delete every node and relationship before the page's graph is created."""
    every_node = node(name="n")
    return match(every_node).detach_delete(every_node).build()


def setup_trail_graph() -> Statement:
    """Create a three-way branching tree of ten levels, built in a CALL subquery."""
    level = name("level")
    trail = name("n")["trail"]
    body = (
        match(node(name="n", properties={"level": level}))
        .unwind(lit(["A", "B", "C"]), name("branch"))
        .create(
            node(name="n").relationship_to(
                node("N", properties={"level": level + 1, "trail": trail + list_(name("branch"))}),
                "R",
            )
        )
    )
    return (
        with_(lit(9).alias("depth"), lit(3).alias("branching"))
        .create(node("N", properties={"level": 0, "trail": lit([])}))
        .with_(raw("*"))
        .unwind(fn("range", 0, name("depth")), name("level"))
        .call(body, imports=("branching", "level"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "patterns/shortest-paths#setup_station_graph": setup_station_graph,
    "patterns/shortest-paths#shortest_one_path": shortest_one_path,
    "patterns/shortest-paths#shortest_two_paths": shortest_two_paths,
    "patterns/shortest-paths#shortest_five_paths": shortest_five_paths,
    "patterns/shortest-paths#all_shortest_paths": all_shortest_paths,
    "patterns/shortest-paths#shortest_two_length_groups": shortest_two_length_groups,
    "patterns/shortest-paths#shortest_eight_length_groups": shortest_eight_length_groups,
    "patterns/shortest-paths#shortest_one_group_stops": shortest_one_group_stops,
    "patterns/shortest-paths#shortest_group_skipping_bromsgrove": shortest_group_skipping_bromsgrove,
    "patterns/shortest-paths#shortest_group_with_inline_predicate": shortest_group_with_inline_predicate,
    "patterns/shortest-paths#shortest_paths_to_every_station": shortest_paths_to_every_station,
    "patterns/shortest-paths#shortest_even_length_paths_to_every_station": shortest_even_length_paths_to_every_station,
    "patterns/shortest-paths#clear_station_graph": clear_station_graph,
    "patterns/shortest-paths#setup_trail_graph": setup_trail_graph,
}
