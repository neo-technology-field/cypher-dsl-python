"""Public-DSL transcriptions for the unique relationship paths statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/patterns/unique-relationship-paths.json``; these transcriptions do not restate it.
The page's setup statement gets a transcription too, because it is an ordinary query the library
builds.
"""

from collections.abc import Callable

from cypher_dsl import (
    Quantifier,
    Statement,
    count,
    create,
    fn,
    list_comprehension,
    match,
    name,
    node,
    nodes,
    path_phrase,
    relationships,
)


def setup_bridge_graph() -> Statement:
    """Create the four locations and seven bridges of Königsberg that the page traverses."""
    kneiphof = node("Location", name="kneiphof", properties={"name": "Kneiphof"})
    north_bank = node("Location", name="northBank", properties={"name": "North Bank"})
    south_bank = node("Location", name="southBank", properties={"name": "South Bank"})
    lomse = node("Location", name="lomse", properties={"name": "Lomse"})
    return create(
        kneiphof,
        north_bank,
        south_bank,
        lomse,
        kneiphof.relationship_to(north_bank, "BRIDGE", properties={"id": 1}),
        kneiphof.relationship_to(south_bank, "BRIDGE", properties={"id": 6}),
        kneiphof.relationship_to(lomse, "BRIDGE", properties={"id": 7}),
        north_bank.relationship_to(kneiphof, "BRIDGE", properties={"id": 5}),
        north_bank.relationship_to(lomse, "BRIDGE", properties={"id": 2}),
        south_bank.relationship_to(kneiphof, "BRIDGE", properties={"id": 4}),
        south_bank.relationship_to(lomse, "BRIDGE", properties={"id": 3}),
    ).build()


def five_bridge_walk() -> Statement:
    """Return the locations and bridge ids of a five-bridge walk out of Kneiphof."""
    kneiphof = node("Location", properties={"name": "Kneiphof"})
    bridges = kneiphof.relationship_to(node(), "BRIDGE", quantifier=Quantifier.exactly(5))
    path = name("p")
    return (
        match(path_phrase(bridges, variable=path))
        .returning(
            list_comprehension(name("n"), nodes(path), result=name("n")["name"]).alias("locations"),
            list_comprehension(name("r"), relationships(path), result=name("r")["id"]).alias("crossedBridges"),
        )
        .build()
    )


def six_bridge_walks() -> Statement:
    """Count the six-bridge walks out of Kneiphof and report one of them."""
    kneiphof = node("Location", properties={"name": "Kneiphof"})
    bridges = kneiphof.relationship_with(node(), "BRIDGE", quantifier=Quantifier.exactly(6))
    path = name("p")
    sample = name("samplePath")
    return (
        match(path_phrase(bridges, variable=path))
        .with_(count(path).alias("pathCount"), fn("collect", path)[0].alias("samplePath"))
        .order_by(name("pathCount"))
        .returning(
            name("pathCount"),
            list_comprehension(name("n"), nodes(sample), result=name("n")["name"]).alias("samplePathLocations"),
            list_comprehension(name("r"), relationships(sample), result=name("r")["id"]).alias("samplePathBridges"),
        )
        .build()
    )


def seven_bridge_walks() -> Statement:
    """Count the undirected seven-bridge walks out of Kneiphof."""
    kneiphof = node("Location", properties={"name": "Kneiphof"})
    bridges = kneiphof.relationship_with(node(), quantifier=Quantifier.exactly(7))
    path = name("p")
    return match(path_phrase(bridges, variable=path)).returning(count(path).alias("pathCount")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "patterns/unique-relationship-paths#setup_bridge_graph": setup_bridge_graph,
    "patterns/unique-relationship-paths#five_bridge_walk": five_bridge_walk,
    "patterns/unique-relationship-paths#six_bridge_walks": six_bridge_walks,
    "patterns/unique-relationship-paths#seven_bridge_walks": seven_bridge_walks,
}
