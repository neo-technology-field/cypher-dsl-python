"""Public-DSL transcriptions for the variable-length paths page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/patterns/variable-length-paths.json``; these transcriptions do not restate it. The
setup statements get transcriptions too, because they are ordinary queries the library builds. The
one statement that writes the legacy ``-[:NEXT]->{1,10}`` form has no transcription, because the
library renders quantified path patterns instead.
"""

from collections.abc import Callable

from cypher_dsl import (
    Quantifier,
    Statement,
    all_shortest,
    assign,
    asterisk,
    condition,
    count,
    create,
    fn,
    list_comprehension,
    match,
    name,
    node,
    path_phrase,
    raw,
    reduce,
    union,
)


def setup_stop_graph() -> Statement:
    """Create the stations, stops and links the first examples query."""
    peckham_rye = node("Station", name="pmr", properties={"name": "Peckham Rye"})
    denmark_hill = node("Station", name="dmk", properties={"name": "Denmark Hill"})
    clapham_high_street = node("Station", name="clp", properties={"name": "Clapham High Street"})
    wandsworth_road = node("Station", name="wwr", properties={"name": "Wandsworth Road"})
    clapham_junction = node("Station", name="clj", properties={"name": "Clapham Junction"})
    s1 = node("Stop", name="s1", properties={"arrives": fn("time", "17:19"), "departs": fn("time", "17:20")})
    s2 = node("Stop", name="s2", properties={"arrives": fn("time", "17:12"), "departs": fn("time", "17:13")})
    s3 = node("Stop", name="s3", properties={"arrives": fn("time", "17:10"), "departs": fn("time", "17:11")})
    s4 = node("Stop", name="s4", properties={"arrives": fn("time", "17:06"), "departs": fn("time", "17:07")})
    s5 = node("Stop", name="s5", properties={"arrives": fn("time", "16:58"), "departs": fn("time", "17:01")})
    s6 = node("Stop", name="s6", properties={"arrives": fn("time", "17:17"), "departs": fn("time", "17:20")})
    s7 = node("Stop", name="s7", properties={"arrives": fn("time", "17:08"), "departs": fn("time", "17:10")})
    return create(
        peckham_rye,
        denmark_hill,
        clapham_high_street,
        wandsworth_road,
        clapham_junction,
        s1,
        s2,
        s3,
        s4,
        s5,
        s6,
        s7,
        clapham_junction.relationship_from(s1, "CALLS_AT"),
        wandsworth_road.relationship_from(s2, "CALLS_AT"),
        clapham_high_street.relationship_from(s3, "CALLS_AT"),
        denmark_hill.relationship_from(s4, "CALLS_AT"),
        peckham_rye.relationship_from(s5, "CALLS_AT"),
        clapham_junction.relationship_from(s6, "CALLS_AT"),
        denmark_hill.relationship_from(s7, "CALLS_AT"),
        s5.relationship_to(s4, "NEXT", properties={"distance": 1.2}),
        s4.relationship_to(s3, "NEXT", properties={"distance": 0.34}),
        s3.relationship_to(s2, "NEXT", properties={"distance": 0.76}),
        s2.relationship_to(s1, "NEXT", properties={"distance": 0.3}),
        s7.relationship_to(s6, "NEXT", properties={"distance": 1.4}),
    ).build()


def explicit_stop_chain() -> Statement:
    """Return the stops on two fixed-length chains between two stations as one union."""
    denmark_hill = node("Station", properties={"name": "Denmark Hill"})
    clapham_junction = node("Station", properties={"name": "Clapham Junction"})
    departure = node("Stop", name="d")
    arrival = node("Stop", name="a")
    first = (
        denmark_hill.relationship_from(departure, "CALLS_AT")
        .relationship_to(node("Stop"), "NEXT")
        .relationship_to(node("Stop"), "NEXT")
        .relationship_to(arrival, "NEXT")
        .relationship_to(clapham_junction, "CALLS_AT")
    )
    second = (
        denmark_hill.relationship_from(departure, "CALLS_AT")
        .relationship_to(arrival, "NEXT")
        .relationship_to(clapham_junction, "CALLS_AT")
    )
    columns = (departure["departs"].alias("departureTime"), arrival["arrives"].alias("arrivalTime"))
    return union(match(first).returning(*columns), match(second).returning(*columns)).build()


def quantified_stop_path() -> Statement:
    """Repeat a two-stop chain three times at most between two named stations."""
    denmark_hill = node("Station", properties={"name": "Denmark Hill"})
    clapham_junction = node("Station", properties={"name": "Clapham Junction"})
    departure = node("Stop", name="d")
    arrival = node("Stop", name="a")
    stops = node("Stop").relationship_to(node("Stop"), "NEXT").quantified(Quantifier.between(1, 3))
    route = path_phrase(
        denmark_hill.relationship_from(departure, "CALLS_AT"),
        stops,
        arrival.relationship_to(clapham_junction, "CALLS_AT"),
    )
    return (
        match(route)
        .returning(departure["departs"].alias("departureTime"), arrival["arrives"].alias("arrivalTime"))
        .build()
    )


def quantified_stop_path_with_limit() -> Statement:
    """Repeat a two-stop chain up to ten times and keep the arrivals before 17:18."""
    denmark_hill = node("Station", name="d", properties={"name": "Denmark Hill"})
    departure = node("Stop", name="n")
    arrival = node("Stop", name="m")
    clapham_junction = node("Station", name="a", properties={"name": "Clapham Junction"})
    stops = node("Stop").relationship_to(node("Stop"), "NEXT").quantified(Quantifier.between(1, 10))
    route = path_phrase(
        denmark_hill.relationship_from(departure, "CALLS_AT"),
        stops,
        arrival.relationship_to(clapham_junction, "CALLS_AT"),
    )
    return (
        match(route)
        .where(arrival["arrives"] < fn("time", "17:18"))
        .returning(departure["departs"].alias("departureTime"))
        .build()
    )


def quantified_anonymous_path() -> Statement:
    """Repeat an unlabelled two-stop chain up to ten times and keep the arrivals before 17:18."""
    denmark_hill = node("Station", name="d", properties={"name": "Denmark Hill"})
    departure = node("Stop", name="n")
    arrival = node("Stop", name="m")
    clapham_junction = node("Station", name="a", properties={"name": "Clapham Junction"})
    stops = node().relationship_to(node(), "NEXT").quantified(Quantifier.between(1, 10))
    route = path_phrase(
        denmark_hill.relationship_from(departure, "CALLS_AT"),
        stops,
        arrival.relationship_to(clapham_junction, "CALLS_AT"),
    )
    return (
        match(route)
        .where(arrival["arrives"] < fn("time", "17:18"))
        .returning(departure["departs"].alias("departureTime"))
        .build()
    )


def quantified_path_group_variables() -> Statement:
    """Read the nodes and relationships each repetition of a quantified path matched."""
    denmark_hill = node("Station", properties={"name": "Denmark Hill"})
    clapham_junction = node("Station", properties={"name": "Clapham Junction"})
    origin = node(name="origin")
    stops = node(name="l").relationship_to(node(name="m"), "NEXT", name="r").quantified(Quantifier.between(1, 3))
    route = path_phrase(
        denmark_hill.relationship_from(origin, "CALLS_AT"),
        stops,
        node().relationship_to(clapham_junction, "CALLS_AT"),
    )
    departures = origin["departs"] + list_comprehension(name("stop"), name("m"), result=name("stop")["departs"])
    distance = reduce(
        name("acc"),
        0.0,
        name("next"),
        name("r"),
        fn("round", name("acc") + name("next")["distance"], 2),
    )
    return match(route).returning(departures.alias("departureTimes"), distance.alias("totalDistance")).build()


def delete_all_nodes() -> Statement:
    """Delete every node and its relationships."""
    return match(node(name="n")).detach_delete(name("n")).build()


def setup_station_graph() -> Statement:
    """Create the stations, their points and the links the later examples query."""
    london_bridge = node("Station", name="lbg", properties={"name": "London Bridge"})
    blackfriars = node("Station", name="bfr", properties={"name": "London Blackfriars"})
    elephant = node("Station", name="eph", properties={"name": "Elephant & Castle"})
    denmark_hill = node("Station", name="dmk", properties={"name": "Denmark Hill"})
    peckham_rye = node("Station", name="pmr", properties={"name": "Peckham Rye"})
    queens_road = node("Station", name="qrp", properties={"name": "Queens Rd Peckham"})
    south_bermondsey = node("Station", name="sbm", properties={"name": "South Bermondsey"})
    loughborough = node("Station", name="lgj", properties={"name": "Loughborough Jn"})
    herne_hill = node("Station", name="hnh", properties={"name": "Herne Hill"})
    tulse_hill = node("Station", name="tuh", properties={"name": "Tulse Hill"})
    north_dulwich = node("Station", name="ndl", properties={"name": "North Dulwich"})
    east_dulwich = node("Station", name="edw", properties={"name": "East Dulwich"})
    brixton = node("Station", name="brx", properties={"name": "Brixton"})
    locations = (
        assign(london_bridge["location"], fn("point", {"longitude": -0.08609, "latitude": 51.50502})),
        assign(blackfriars["location"], fn("point", {"longitude": -0.10333, "latitude": 51.51181})),
        assign(elephant["location"], fn("point", {"longitude": -0.09873, "latitude": 51.49403})),
        assign(denmark_hill["location"], fn("point", {"longitude": -0.08936, "latitude": 51.4682})),
        assign(peckham_rye["location"], fn("point", {"longitude": -0.06941, "latitude": 51.47003})),
        assign(queens_road["location"], fn("point", {"longitude": -0.05731, "latitude": 51.47357})),
        assign(south_bermondsey["location"], fn("point", {"longitude": -0.05468, "latitude": 51.48814})),
        assign(loughborough["location"], fn("point", {"longitude": -0.10218, "latitude": 51.4663})),
        assign(herne_hill["location"], fn("point", {"longitude": -0.10229, "latitude": 51.45331})),
        assign(tulse_hill["location"], fn("point", {"longitude": -0.10508, "latitude": 51.43986})),
        assign(north_dulwich["location"], fn("point", {"longitude": -0.08792, "latitude": 51.45451})),
        assign(east_dulwich["location"], fn("point", {"longitude": -0.08057, "latitude": 51.46149})),
        assign(brixton["location"], fn("point", {"longitude": -0.11418, "latitude": 51.4633})),
    )
    return (
        create(
            london_bridge,
            blackfriars,
            elephant,
            denmark_hill,
            peckham_rye,
            queens_road,
            south_bermondsey,
            loughborough,
            herne_hill,
            tulse_hill,
            north_dulwich,
            east_dulwich,
            brixton,
        )
        .set_(*locations)
        .create(
            london_bridge.relationship_from(blackfriars, "LINK", properties={"distance": 1.13}),
            blackfriars.relationship_from(elephant, "LINK", properties={"distance": 1.21}),
            elephant.relationship_to(denmark_hill, "LINK", properties={"distance": 2.6}),
            denmark_hill.relationship_to(peckham_rye, "LINK", properties={"distance": 0.86}),
            peckham_rye.relationship_to(queens_road, "LINK", properties={"distance": 0.71}),
            queens_road.relationship_from(south_bermondsey, "LINK", properties={"distance": 0.95}),
            south_bermondsey.relationship_from(london_bridge, "LINK", properties={"distance": 1.8}),
            loughborough.relationship_to(herne_hill, "LINK", properties={"distance": 0.88}),
            herne_hill.relationship_to(tulse_hill, "LINK", properties={"distance": 1.08}),
            tulse_hill.relationship_from(north_dulwich, "LINK", properties={"distance": 1.29}),
            north_dulwich.relationship_to(east_dulwich, "LINK", properties={"distance": 0.53}),
            east_dulwich.relationship_to(peckham_rye, "LINK", properties={"distance": 0.84}),
            elephant.relationship_to(loughborough, "LINK", properties={"distance": 2.01}),
            denmark_hill.relationship_to(brixton, "LINK", properties={"distance": 1.11}),
            brixton.relationship_to(herne_hill, "LINK", properties={"distance": 0.51}),
        )
        .build()
    )


def all_shortest_quantified_link() -> Statement:
    """Return every shortest link path between two named stations with its stops and distance."""
    blackfriars = node("Station", name="bfr", properties={"name": "London Blackfriars"})
    north_dulwich = node("Station", name="ndl", properties={"name": "North Dulwich"})
    links = node(name="bfr").relationship_with(node(name="ndl"), "LINK", quantifier=Quantifier.one_or_more())
    path = name("p")
    stops = list_comprehension(name("n"), fn("nodes", path), result=name("n")["name"])
    distance = reduce(
        name("acc"),
        0,
        name("r"),
        fn("relationships", path),
        fn("round", name("acc") + name("r")["distance"], 2),
    )
    return (
        match(blackfriars, north_dulwich)
        .match(path_phrase(links, variable=path, selector=all_shortest()))
        .returning(stops.alias("stops"), fn("length", path).alias("stopCount"), distance.alias("distance"))
        .build()
    )


def cheapest_quantified_link() -> Statement:
    """Return the cheapest link path between two named stations by its total distance."""
    blackfriars = node("Station", name="bfr", properties={"name": "London Blackfriars"})
    north_dulwich = node("Station", name="ndl", properties={"name": "North Dulwich"})
    links = node(name="bfr").relationship_with(node(name="ndl"), "LINK", quantifier=Quantifier.one_or_more())
    path = name("p")
    distance = reduce(
        name("acc"),
        0,
        name("r"),
        fn("relationships", path),
        fn("round", name("acc") + name("r")["distance"], 2),
    )
    return (
        match(blackfriars, north_dulwich)
        .match(path_phrase(links, variable=path))
        .returning(distance.alias("distance"))
        .order_by(name("distance"))
        .limit(1)
        .build()
    )


def count_quantified_link_paths() -> Statement:
    """Count the link paths between two named stations."""
    blackfriars = node("Station", name="bfr", properties={"name": "London Blackfriars"})
    north_dulwich = node("Station", name="ndl", properties={"name": "North Dulwich"})
    links = node(name="bfr").relationship_with(node(name="ndl"), "LINK", quantifier=Quantifier.one_or_more())
    return (
        match(blackfriars, north_dulwich)
        .match(path_phrase(links, variable=name("p")))
        .returning(count(asterisk()).alias("numPaths"))
        .build()
    )


def quantified_link_heuristic() -> Statement:
    """Walk link paths that move away from North Dulwich at each repetition."""
    blackfriars = node("Station", name="bfr", properties={"name": "London Blackfriars"})
    north_dulwich = node("Station", name="ndl", properties={"name": "North Dulwich"})
    path = name("p")
    step_from = node(name="a")
    step_to = node("Station", name="b")
    predicate = fn("point.distance", step_from["location"], north_dulwich["location"]) > fn(
        "point.distance", step_to["location"], north_dulwich["location"]
    )
    links = step_from.relationship_with(step_to, "LINK").quantified(Quantifier.one_or_more(), where=predicate)
    distance = reduce(
        name("acc"),
        0,
        name("r"),
        fn("relationships", path),
        fn("round", name("acc") + name("r")["distance"], 2),
    )
    return (
        match(blackfriars, north_dulwich)
        .match(path_phrase(node(name="bfr"), links, node(name="ndl"), variable=path))
        .returning(distance.alias("distance"))
        .build()
    )


def quantified_link_distance_bound() -> Statement:
    """Keep the cheapest link paths shorter than 6.05 by an accumulating distance check."""
    blackfriars = node("Station", name="bfr", properties={"name": "London Blackfriars"})
    north_dulwich = node("Station", name="ndl", properties={"name": "North Dulwich"})
    path = name("p")
    steps = node(name="a").relationship_with(node("Station", name="b"), "LINK", name="l")
    links = steps.quantified(Quantifier.one_or_more())
    within_bound = condition(
        raw("allReduce(pathLength = 0, link IN l | pathLength + link.distance, pathLength < 6.05)")
    )
    distance = reduce(
        name("acc"),
        0,
        name("r"),
        fn("relationships", path),
        fn("round", name("acc") + name("r")["distance"], 2),
    )
    return (
        match(blackfriars, north_dulwich)
        .match(path_phrase(node(name="bfr"), links, node(name="ndl"), variable=path))
        .where(within_bound)
        .returning(distance.alias("distance"))
        .order_by(name("distance"))
        .limit(1)
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "patterns/variable-length-paths#setup_stop_graph": setup_stop_graph,
    "patterns/variable-length-paths#explicit_stop_chain": explicit_stop_chain,
    "patterns/variable-length-paths#quantified_stop_path": quantified_stop_path,
    "patterns/variable-length-paths#quantified_stop_path_with_limit": quantified_stop_path_with_limit,
    "patterns/variable-length-paths#quantified_anonymous_path": quantified_anonymous_path,
    "patterns/variable-length-paths#quantified_path_group_variables": quantified_path_group_variables,
    "patterns/variable-length-paths#delete_all_nodes": delete_all_nodes,
    "patterns/variable-length-paths#setup_station_graph": setup_station_graph,
    "patterns/variable-length-paths#all_shortest_quantified_link": all_shortest_quantified_link,
    "patterns/variable-length-paths#cheapest_quantified_link": cheapest_quantified_link,
    "patterns/variable-length-paths#count_quantified_link_paths": count_quantified_link_paths,
    "patterns/variable-length-paths#quantified_link_heuristic": quantified_link_heuristic,
    "patterns/variable-length-paths#quantified_link_distance_bound": quantified_link_distance_bound,
}
