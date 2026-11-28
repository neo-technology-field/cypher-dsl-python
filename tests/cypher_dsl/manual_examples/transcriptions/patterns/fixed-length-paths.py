"""Public-DSL transcriptions for the fixed-length path statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/patterns/fixed-length-paths.json``; these transcriptions do not restate it. The
page's setup statement gets a transcription too, because it is an ordinary query the library
builds.
"""

from collections.abc import Callable

from cypher_dsl import Statement, create, fn, match, name, node, starts_with


def station_named_preston() -> Statement:
    """Match the station whose name starts with Preston, filtering inside the node pattern."""
    station = node("Station", name="n", predicate=starts_with(name("n")["name"], "Preston"))
    return match(station).returning(station).build()


def setup_route_graph() -> Statement:
    """Create the stations and stops the page's route examples traverse."""
    peckham_rye = node("Station", name="pmr", properties={"name": "Peckham Rye"})
    denmark_hill = node("Station", name="dmk", properties={"name": "Denmark Hill"})
    london_victoria = node("Station", name="vic", properties={"name": "London Victoria"})
    clapham_high_street = node("Station", name="clp", properties={"name": "Clapham High Street"})
    elephant_and_castle = node("Station", name="eph", properties={"name": "Elephant & Castle"})
    stop_1 = node("Stop", name="s1", properties={"departs": fn("time", "11:55")})
    stop_2 = node("Stop", name="s2", properties={"departs": fn("time", "11:44")})
    stop_3 = node("Stop", name="s3", properties={"departs": fn("time", "11:40")})
    stop_4 = node("Stop", name="s4", properties={"departs": fn("time", "11:41")})
    stop_5 = node("Stop", name="s5", properties={"departs": fn("time", "11:37")})
    stop_6 = node("Stop", name="s6", properties={"departs": fn("time", "11:33")})
    stop_7 = node("Stop", name="s7", properties={"departs": fn("time", "11:54")})
    stop_8 = node("Stop", name="s8", properties={"departs": fn("time", "11:47")})
    stop_9 = node("Stop", name="s9", properties={"departs": fn("time", "11:44")})
    return create(
        peckham_rye,
        denmark_hill,
        london_victoria,
        clapham_high_street,
        elephant_and_castle,
        london_victoria.relationship_from(stop_1, "CALLS_AT"),
        denmark_hill.relationship_from(stop_2, "CALLS_AT").relationship_to(stop_1, "NEXT"),
        peckham_rye.relationship_from(stop_3, "CALLS_AT").relationship_to(stop_2, "NEXT"),
        clapham_high_street.relationship_from(stop_4, "CALLS_AT"),
        denmark_hill.relationship_from(stop_5, "CALLS_AT").relationship_to(stop_4, "NEXT"),
        peckham_rye.relationship_from(stop_6, "CALLS_AT").relationship_to(stop_5, "NEXT"),
        elephant_and_castle.relationship_from(stop_7, "CALLS_AT"),
        denmark_hill.relationship_from(stop_8, "CALLS_AT").relationship_to(stop_7, "NEXT"),
        peckham_rye.relationship_from(stop_9, "CALLS_AT").relationship_to(stop_8, "NEXT"),
    ).build()


def denmark_hill_departures() -> Statement:
    """Return the departure time of every stop that calls at Denmark Hill."""
    stop = node("Stop", name="s")
    denmark_hill = node("Station", properties={"name": "Denmark Hill"})
    return (
        match(stop.relationship_to(denmark_hill, "CALLS_AT")).returning(stop["departs"].alias("departureTime")).build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "patterns/fixed-length-paths#station_named_preston": station_named_preston,
    "patterns/fixed-length-paths#setup_route_graph": setup_route_graph,
    "patterns/fixed-length-paths#denmark_hill_departures": denmark_hill_departures,
}
