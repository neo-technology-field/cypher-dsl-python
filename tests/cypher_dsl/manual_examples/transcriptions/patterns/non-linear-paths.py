"""Public-DSL transcriptions for the non-linear paths page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/patterns/non-linear-paths.json``; these transcriptions do not restate it. The two
``CREATE`` examples set up the page's graph and are ordinary queries the library builds.
"""

from collections.abc import Callable

from cypher_dsl import (
    Quantifier,
    Statement,
    create,
    fn,
    match,
    name,
    node,
)


def create_intercity_stops() -> Statement:
    """Create the Birmingham, Coventry and London Euston stations and their stops."""
    bhi = node("Station", name="bhi", properties={"name": "Birmingham International"})
    cov = node("Station", name="cov", properties={"name": "Coventry"})
    eus = node("Station", name="eus", properties={"name": "London Euston"})
    s1 = node("Stop", name="s1", properties={"departs": fn("time", "12:03")})
    s2 = node("Stop", name="s2", properties={"departs": fn("time", "11:33")})
    s3 = node("Stop", name="s3", properties={"departs": fn("time", "15:54")})
    s4 = node("Stop", name="s4", properties={"departs": fn("time", "14:45")})
    s5 = node("Stop", name="s5", properties={"departs": fn("time", "09:34")})
    s6 = node("Stop", name="s6", properties={"departs": fn("time", "08:40")})
    return create(
        bhi,
        cov,
        eus,
        bhi.relationship_from(s1, "CALLS_AT"),
        cov.relationship_from(s2, "CALLS_AT").relationship_to(s1, "NEXT"),
        eus.relationship_from(s3, "CALLS_AT"),
        cov.relationship_from(s4, "CALLS_AT").relationship_to(s3, "NEXT"),
        cov.relationship_from(s5, "CALLS_AT"),
        eus.relationship_from(s6, "CALLS_AT").relationship_to(s5, "NEXT"),
    ).build()


def euston_coventry_return() -> Statement:
    """Match a Euston to Coventry return journey and return both departure pairs."""
    euston = node("Station", name="n", properties={"name": "London Euston"})
    s1 = node("Stop", name="s1")
    s2 = node("Stop", name="s2")
    s3 = node("Stop", name="s3")
    s4 = node("Stop", name="s4")
    coventry = node("Station", properties={"name": "Coventry"})
    journey = (
        euston.relationship_from(s1, "CALLS_AT")
        .relationship_to(s2, "NEXT")
        .relationship_to(coventry, "CALLS_AT")
        .relationship_from(s3, "CALLS_AT")
        .relationship_to(s4, "NEXT")
        .relationship_to(node(name="n"), "CALLS_AT")
    )
    return (
        match(journey)
        .returning(
            (s1["departs"] + "-" + s2["departs"]).alias("outbound"),
            (s3["departs"] + "-" + s4["departs"]).alias("return"),
        )
        .build()
    )


def clear_graph() -> Statement:
    """Detach and delete every node in the graph."""
    every_node = node(name="n")
    return match(every_node).detach_delete(name("n")).build()


def create_harrogate_leeds_stops() -> Statement:
    """Create the Harrogate line stations and the stops that call at them."""
    hgt = node("Station", name="hgt", properties={"name": "Harrogate"})
    lds = node("Station", name="lds", properties={"name": "Leeds"})
    sbe = node("Station", name="sbe", properties={"name": "Starbeck"})
    hbp = node("Station", name="hbp", properties={"name": "Hornbeam Park"})
    wet = node("Station", name="wet", properties={"name": "Weeton"})
    hrs = node("Station", name="hrs", properties={"name": "Horsforth"})
    hdy = node("Station", name="hdy", properties={"name": "Headingley"})
    buy = node("Station", name="buy", properties={"name": "Burley Park"})
    pnl = node("Station", name="pnl", properties={"name": "Pannal"})
    hud = node("Station", name="hud", properties={"name": "Huddersfield"})
    s1 = node("Stop", name="s1", properties={"departs": fn("time", "11:11")})
    s2 = node("Stop", name="s2", properties={"arrives": fn("time", "11:16"), "departs": fn("time", "11:17")})
    s3 = node("Stop", name="s3", properties={"arrives": fn("time", "11:19"), "departs": fn("time", "11:20")})
    s4 = node("Stop", name="s4", properties={"arrives": fn("time", "11:24"), "departs": fn("time", "11:25")})
    s5 = node("Stop", name="s5", properties={"arrives": fn("time", "11:29"), "departs": fn("time", "11:30")})
    s6 = node("Stop", name="s6", properties={"arrives": fn("time", "11:38"), "departs": fn("time", "11:39")})
    s7 = node("Stop", name="s7", properties={"arrives": fn("time", "11:40"), "departs": fn("time", "11:43")})
    s8 = node("Stop", name="s8", properties={"arrives": fn("time", "11:44"), "departs": fn("time", "11:45")})
    s9 = node("Stop", name="s9", properties={"arrives": fn("time", "11:53")})
    s21 = node("Stop", name="s21", properties={"arrives": fn("time", "11:25")})
    s211 = node("Stop", name="s211", properties={"departs": fn("time", "11:00")})
    s10 = node("Stop", name="s10", properties={"arrives": fn("time", "11:45")})
    s101 = node("Stop", name="s101", properties={"departs": fn("time", "11:20")})
    s11 = node("Stop", name="s11", properties={"arrives": fn("time", "12:05")})
    s111 = node("Stop", name="s111", properties={"departs": fn("time", "11:40")})
    s12 = node("Stop", name="s12", properties={"arrives": fn("time", "12:07")})
    s121 = node("Stop", name="s121", properties={"departs": fn("time", "11:50")})
    s13 = node("Stop", name="s13", properties={"arrives": fn("time", "12:37")})
    s131 = node("Stop", name="s131", properties={"departs": fn("time", "12:20")})
    return create(
        hgt,
        lds,
        sbe,
        hbp,
        wet,
        hrs,
        hdy,
        buy,
        pnl,
        hud,
        s9,
        s8,
        s7,
        s6,
        s5,
        s4,
        s3,
        s2,
        s1,
        s21,
        s211,
        s10,
        s101,
        s11,
        s111,
        s12,
        s121,
        s13,
        s131,
        lds.relationship_from(s9, "CALLS_AT"),
        buy.relationship_from(s8, "CALLS_AT").relationship_to(s9, "NEXT"),
        hdy.relationship_from(s7, "CALLS_AT").relationship_to(s8, "NEXT"),
        hrs.relationship_from(s6, "CALLS_AT").relationship_to(s7, "NEXT"),
        wet.relationship_from(s5, "CALLS_AT").relationship_to(s6, "NEXT"),
        pnl.relationship_from(s4, "CALLS_AT").relationship_to(s5, "NEXT"),
        hbp.relationship_from(s3, "CALLS_AT").relationship_to(s4, "NEXT"),
        hgt.relationship_from(s2, "CALLS_AT").relationship_to(s3, "NEXT"),
        sbe.relationship_from(s1, "CALLS_AT").relationship_to(s2, "NEXT"),
        lds.relationship_from(s21, "CALLS_AT"),
        hgt.relationship_from(s211, "CALLS_AT").relationship_to(s21, "NEXT"),
        lds.relationship_from(s10, "CALLS_AT"),
        hgt.relationship_from(s101, "CALLS_AT").relationship_to(s10, "NEXT"),
        lds.relationship_from(s11, "CALLS_AT"),
        hgt.relationship_from(s111, "CALLS_AT").relationship_to(s11, "NEXT"),
        hud.relationship_from(s12, "CALLS_AT"),
        lds.relationship_from(s121, "CALLS_AT").relationship_to(s12, "NEXT"),
        hud.relationship_from(s13, "CALLS_AT"),
        lds.relationship_from(s131, "CALLS_AT").relationship_to(s13, "NEXT"),
    ).build()


def starbeck_to_huddersfield_journeys() -> Statement:
    """Match journeys that change at a shared station and return the earliest arrival."""
    a = node("Stop", name="a", properties={"departs": fn("time", "11:11")})
    b = node(name="b")
    c = node("Stop", name="c")
    lds = node("Station", name="lds", properties={"name": "Leeds"})
    change_at = node("Station", name="l")
    m = node("Stop", name="m")
    n = node("Stop", name="n")
    x = node("Stop", name="x")
    y = node("Stop", name="y")
    first = (
        node("Station", properties={"name": "Starbeck"})
        .relationship_from(a, "CALLS_AT")
        .relationship_to(b, "NEXT", quantifier=Quantifier.zero_or_more())
        .relationship_to(c, "NEXT", quantifier=Quantifier.zero_or_more())
        .relationship_to(lds, "CALLS_AT")
    )
    second = (
        node(name="b")
        .relationship_to(change_at, "CALLS_AT")
        .relationship_from(m, "CALLS_AT")
        .relationship_to(n, "NEXT", quantifier=Quantifier.zero_or_more())
        .relationship_to(node(name="lds"), "CALLS_AT")
    )
    third = (
        node(name="lds")
        .relationship_from(x, "CALLS_AT")
        .relationship_to(y, "NEXT", quantifier=Quantifier.zero_or_more())
        .relationship_to(node("Station", properties={"name": "Huddersfield"}), "CALLS_AT")
    )
    return (
        match(first, second, third)
        .where((b["arrives"] < m["departs"]) & (n["arrives"] < x["departs"]))
        .returning(
            a["departs"].alias("departs"),
            change_at["name"].alias("changeAt"),
            m["departs"].alias("changeDeparts"),
            y["arrives"].alias("arrives"),
        )
        .order_by(y["arrives"])
        .limit(1)
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "patterns/non-linear-paths#create_intercity_stops": create_intercity_stops,
    "patterns/non-linear-paths#euston_coventry_return": euston_coventry_return,
    "patterns/non-linear-paths#clear_graph": clear_graph,
    "patterns/non-linear-paths#create_harrogate_leeds_stops": create_harrogate_leeds_stops,
    "patterns/non-linear-paths#starbeck_to_huddersfield_journeys": starbeck_to_huddersfield_journeys,
}
