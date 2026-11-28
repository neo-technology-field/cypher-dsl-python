"""Public-DSL transcriptions for the patterns primer statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/patterns/primer.json``; these transcriptions do not restate it. An example that
sets up the primer's rail network gets a transcription too, because it is an ordinary query the
library builds.
"""

from collections.abc import Callable

from cypher_dsl import (
    Quantifier,
    Statement,
    all_shortest,
    asterisk,
    count,
    create,
    exists,
    fn,
    list_comprehension,
    match,
    name,
    node,
    nodes,
    path_phrase,
    reduce,
    shortest,
)


def setup_rail_network() -> Statement:
    """Create the stations, stops and links the primer examples query."""
    denmark_hill = node("Station", name="n1", properties={"name": "Denmark Hill"})
    battersea_park = node("Station", name="n5", properties={"name": "Battersea Park"})
    wandsworth_road = node("Station", name="n6", properties={"name": "Wandsworth Road"})
    clapham_high_street = node("Station", name="n15", properties={"name": "Clapham High Street"})
    peckham_rye = node("Station", name="n16", properties={"name": "Peckham Rye"})
    brixton = node("Station", name="n17", properties={"name": "Brixton"})
    london_victoria = node("Station", name="n14", properties={"name": "London Victoria"})
    clapham_junction = node("Station", name="n18", properties={"name": "Clapham Junction"})
    p10 = node("Stop", name="p10", properties={"departs": fn("time", "22:37"), "arrives": fn("time", "22:36")})
    p0 = node("Stop", name="p0", properties={"departs": fn("time", "22:41"), "arrives": fn("time", "22:41")})
    p2 = node("Stop", name="p2", properties={"departs": fn("time", "22:43"), "arrives": fn("time", "22:43")})
    p17 = node("Stop", name="p17", properties={"arrives": fn("time", "22:50"), "departs": fn("time", "22:50")})
    p18 = node("Stop", name="p18", properties={"arrives": fn("time", "22:46"), "departs": fn("time", "22:46")})
    p19 = node("Stop", name="p19", properties={"departs": fn("time", "22:33"), "arrives": fn("time", "22:31")})
    p21 = node("Stop", name="p21", properties={"arrives": fn("time", "22:55")})
    p20 = node("Stop", name="p20", properties={"departs": fn("time", "22:44"), "arrives": fn("time", "22:43")})
    p22 = node("Stop", name="p22", properties={"arrives": fn("time", "22:55")})
    p23 = node("Stop", name="p23", properties={"arrives": fn("time", "22:48")})
    return create(
        denmark_hill,
        battersea_park,
        wandsworth_road,
        clapham_high_street,
        peckham_rye,
        brixton,
        london_victoria,
        clapham_junction,
        p10,
        p0,
        p2,
        p17,
        p18,
        p19,
        p21,
        p20,
        p22,
        p23,
        clapham_high_street.relationship_to(denmark_hill, "LINK", properties={"distance": 1.96}).relationship_to(
            peckham_rye, "LINK", properties={"distance": 0.86}
        ),
        clapham_high_street.relationship_to(wandsworth_road, "LINK", properties={"distance": 0.39})
        .relationship_from(battersea_park, "LINK", properties={"distance": 0.7})
        .relationship_to(london_victoria, "LINK", properties={"distance": 1.24}),
        battersea_park.relationship_to(clapham_junction, "LINK", properties={"distance": 1.45}),
        london_victoria.relationship_from(brixton, "LINK", properties={"distance": 3.18}).relationship_to(
            denmark_hill, "LINK", properties={"distance": 1.11}
        ),
        p2.relationship_to(wandsworth_road, "CALLS_AT"),
        p17.relationship_to(battersea_park, "CALLS_AT"),
        p19.relationship_to(peckham_rye, "CALLS_AT"),
        p22.relationship_to(london_victoria, "CALLS_AT"),
        p18.relationship_to(clapham_junction, "CALLS_AT"),
        p0.relationship_to(clapham_high_street, "CALLS_AT"),
        p23.relationship_to(battersea_park, "CALLS_AT"),
        p20.relationship_to(denmark_hill, "CALLS_AT"),
        p21.relationship_to(london_victoria, "CALLS_AT"),
        p10.relationship_to(denmark_hill, "CALLS_AT"),
        p19.relationship_to(p10, "NEXT")
        .relationship_to(p0, "NEXT")
        .relationship_to(p2, "NEXT")
        .relationship_to(p23, "NEXT"),
        p22.relationship_from(p17, "NEXT").relationship_from(p18, "NEXT"),
        p21.relationship_from(p20, "NEXT"),
    ).build()


def node_count() -> Statement:
    """Count every node in the graph."""
    return match(node()).returning(count(asterisk()).alias("numNodes")).build()


def stop_count() -> Statement:
    """Count the stops in the graph."""
    return match(node("Stop")).returning(count(asterisk()).alias("numStops")).build()


def arrival_at_denmark_hill() -> Statement:
    """Return the arrival time of every stop calling at Denmark Hill."""
    stop = node("Stop", name="s")
    station = node("Station", properties={"name": "Denmark Hill"})
    return match(stop.relationship_to(station, "CALLS_AT")).returning(stop["arrives"].alias("arrivalTime")).build()


def next_calling_point() -> Statement:
    """Return the station after the 22:37 departure from Denmark Hill."""
    station = node("Station", properties={"name": "Denmark Hill"})
    stop = node("Stop", name="s", predicate=name("s")["departs"] == fn("time", "22:37"))
    destination = node("Station", name="d")
    route = (
        station.relationship_from(stop, "CALLS_AT")
        .relationship_to(node("Stop"), "NEXT")
        .relationship_to(destination, "CALLS_AT")
    )
    return match(route).returning(destination["name"].alias("nextCallingPoint")).build()


def total_distance_to_clapham_junction() -> Statement:
    """Sum the link distances on any route between two stations."""
    peckham_rye = node("Station", properties={"name": "Peckham Rye"})
    clapham_junction = node("Station", properties={"name": "Clapham Junction"})
    links = peckham_rye.relationship_with(clapham_junction, "LINK", name="link", quantifier=Quantifier.one_or_more())
    total = reduce(
        name("acc"),
        0.0,
        name("l"),
        name("link"),
        fn("round", name("acc") + name("l")["distance"], 2),
    )
    return match(links).returning(total.alias("totalDistance")).build()


def calling_points_near_peckham_rye() -> Statement:
    """Walk repeated short links and list every station on the way."""
    peckham_rye = node("Station", properties={"name": "Peckham Rye"})
    london_victoria = node("Station", properties={"name": "London Victoria"})
    near_link = (
        node()
        .relationship_with(node(name="s"), "LINK", name="link")
        .quantified(Quantifier.one_or_more(), where=name("link")["distance"] <= 2)
    )
    route = path_phrase(peckham_rye, near_link, london_victoria)
    return (
        match(route).unwind(name("s"), name("station")).returning(name("station")["name"].alias("callingPoint")).build()
    )


def final_destination() -> Statement:
    """Return the last stop and station on a journey from Denmark Hill."""
    denmark_hill = node("Station", properties={"name": "Denmark Hill"})
    first_stop = node("Stop", name="s1")
    last_stop = node(
        "Stop",
        name="sN",
        predicate=~exists(match(node(name="sN").relationship_to(node("Stop"), "NEXT"))),
    )
    destination = node("Station", name="d")
    journey = (
        denmark_hill.relationship_from(first_stop, "CALLS_AT")
        .relationship_to(last_stop, "NEXT", quantifier=Quantifier.one_or_more())
        .relationship_to(destination, "CALLS_AT")
    )
    return (
        match(journey)
        .returning(
            first_stop["departs"].alias("departure"),
            last_stop["arrives"].alias("arrival"),
            destination["name"].alias("finalDestination"),
        )
        .build()
    )


def calling_points_to_battersea_park() -> Statement:
    """Unwind the stops of a repeated ride and return each one's station."""
    peckham_rye = node("Station", properties={"name": "Peckham Rye"})
    next_stop = node().relationship_to(node("Stop", name="s"), "NEXT").quantified(Quantifier.one_or_more())
    battersea_park = node().relationship_to(node("Station", properties={"name": "Battersea Park"}), "CALLS_AT")
    route = path_phrase(peckham_rye.relationship_from(node("Stop"), "CALLS_AT"), next_stop, battersea_park)
    stop = node(name="stop")
    station = node("Station", name="station")
    return (
        match(route)
        .unwind(name("s"), name("stop"))
        .match(stop.relationship_to(station, "CALLS_AT"))
        .returning(name("stop")["arrives"].alias("arrival"), station["name"].alias("callingPoint"))
        .build()
    )


def stations_on_a_loop() -> Statement:
    """List the distinct stations a repeated link returns to."""
    station = node("Station", name="n")
    loop = station.relationship_with(node(name="n"), "LINK", quantifier=Quantifier.one_or_more())
    return match(loop).returning(station["name"].alias("station")).distinct().build()


def change_at_clapham_junction() -> Statement:
    """Find the change station between a Denmark Hill stop and a Clapham Junction stop."""
    denmark_hill = node("Station", properties={"name": "Denmark Hill"})
    first_stop = node("Stop", name="s1")
    second_stop = node("Stop", name="s2")
    change_station = node("Station", name="c")
    change_stop = node("Stop", name="x")
    first_leg = (
        denmark_hill.relationship_from(first_stop, "CALLS_AT")
        .relationship_to(second_stop, "NEXT", quantifier=Quantifier.one_or_more())
        .relationship_to(change_station, "CALLS_AT")
        .relationship_from(change_stop, "CALLS_AT")
    )
    clapham_junction = node("Station", properties={"name": "Clapham Junction"})
    junction_stop = node("Stop", name="t1")
    second_leg = (
        clapham_junction.relationship_from(junction_stop, "CALLS_AT")
        .relationship_to(node(name="x"), "NEXT", quantifier=Quantifier.one_or_more())
        .relationship_to(node("Stop"), "NEXT", quantifier=Quantifier.one_or_more())
        .relationship_to(node("Station", properties={"name": "London Victoria"}), "CALLS_AT")
    )
    return (
        match(first_leg, second_leg)
        .where((junction_stop["departs"] == fn("time", "22:46")) & (second_stop["arrives"] < change_stop["departs"]))
        .returning(
            first_stop["departs"].alias("departure"),
            second_stop["arrives"].alias("changeArrival"),
            change_station["name"].alias("changeAt"),
        )
        .build()
    )


def shortest_route_to_clapham_junction() -> Statement:
    """Return the shortest link path from Brixton to Clapham Junction."""
    links = node().relationship_with(node("Station"), "LINK").quantified(Quantifier.one_or_more())
    route = path_phrase(
        node("Station", properties={"name": "Brixton"}),
        links,
        node("Station", properties={"name": "Clapham Junction"}),
        variable=name("p"),
        selector=shortest(1),
    )
    stations = list_comprehension(name("station"), nodes(name("p")), result=name("station")["name"])
    return match(route).returning(stations.alias("route")).build()


def all_shortest_routes_to_clapham_junction() -> Statement:
    """Return every shortest link path from Denmark Hill to Clapham Junction."""
    links = node().relationship_with(node("Station"), "LINK").quantified(Quantifier.one_or_more())
    route = path_phrase(
        node("Station", properties={"name": "Denmark Hill"}),
        links,
        node("Station", properties={"name": "Clapham Junction"}),
        variable=name("p"),
        selector=all_shortest(),
    )
    stations = list_comprehension(name("station"), nodes(name("p")), result=name("station")["name"])
    return match(route).returning(stations.alias("route")).build()


def two_shortest_routes_to_clapham_high_street() -> Statement:
    """Return up to two shortest link paths from Denmark Hill to Clapham High Street."""
    links = node().relationship_with(node("Station"), "LINK").quantified(Quantifier.one_or_more())
    route = path_phrase(
        node("Station", properties={"name": "Denmark Hill"}),
        links,
        node("Station", properties={"name": "Clapham High Street"}),
        variable=name("p"),
        selector=shortest(2),
    )
    stations = list_comprehension(name("station"), nodes(name("p")), result=name("station")["name"])
    return match(route).returning(stations.alias("route")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "patterns/primer#setup_rail_network": setup_rail_network,
    "patterns/primer#node_count": node_count,
    "patterns/primer#stop_count": stop_count,
    "patterns/primer#arrival_at_denmark_hill": arrival_at_denmark_hill,
    "patterns/primer#next_calling_point": next_calling_point,
    "patterns/primer#total_distance_to_clapham_junction": total_distance_to_clapham_junction,
    "patterns/primer#calling_points_near_peckham_rye": calling_points_near_peckham_rye,
    "patterns/primer#final_destination": final_destination,
    "patterns/primer#calling_points_to_battersea_park": calling_points_to_battersea_park,
    "patterns/primer#stations_on_a_loop": stations_on_a_loop,
    "patterns/primer#change_at_clapham_junction": change_at_clapham_junction,
    "patterns/primer#shortest_route_to_clapham_junction": shortest_route_to_clapham_junction,
    "patterns/primer#all_shortest_routes_to_clapham_junction": all_shortest_routes_to_clapham_junction,
    "patterns/primer#two_shortest_routes_to_clapham_high_street": two_shortest_routes_to_clapham_high_street,
}
