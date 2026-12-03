"""Public-DSL transcriptions for the RETURN page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page's ``RETURN ALL`` filler form carries
no transcription.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    asterisk,
    create,
    fn,
    lit,
    match,
    name,
    node,
    path_phrase,
    pattern_comprehension,
)


def setup_example_graph() -> Statement:
    """Create the person, film and credits the RETURN examples query."""
    keanu = node(
        "Person",
        name="keanu",
        properties={"name": "Keanu Reeves", "bornIn": "Beirut", "nationality": "Canadian"},
    )
    tai_chi = node("Movie", name="taiChi", properties={"title": "Man of Tai Chi", "released": 2013})
    return create(
        keanu,
        tai_chi,
        keanu.relationship_to(tai_chi, "ACTED_IN"),
        keanu.relationship_to(tai_chi, "DIRECTED"),
    ).build()


def return_a_node() -> Statement:
    """Return the matched node."""
    person = node("Person", properties={"name": "Keanu Reeves"}, name="p")
    return match(person).returning(name("p")).build()


def return_the_relationship_type() -> Statement:
    """Return the type of the matched relationship."""
    person = node("Person", properties={"name": "Keanu Reeves"}, name="p")
    movie = node(name="m")
    credited = person.relationship_to(movie, "ACTED_IN", name="r")
    return match(credited).returning(fn("type", name("r"))).build()


def return_one_property() -> Statement:
    """Return one property of the matched node."""
    person = node("Person", properties={"name": "Keanu Reeves"}, name="p")
    return match(person).returning(person["bornIn"]).build()


def return_a_path() -> Statement:
    """Bind a path variable and return every bound name."""
    keanu = node("Person", name="keanu", properties={"name": "Keanu Reeves"})
    chain = keanu.relationship_to(node(name="m"), name="r")
    return match(path_phrase(chain, variable=name("p"))).returning(asterisk()).build()


def return_an_unusual_name() -> Statement:
    """Bind and read an identifier that holds a space and a backslash."""
    unusual = name("/uncommon variable\\")
    return (
        match(node(name="/uncommon variable\\"))
        .where(unusual["name"] == "Keanu Reeves")
        .returning(unusual["bornIn"])
        .build()
    )


def return_an_aliased_property() -> Statement:
    """Return one property under another name."""
    person = node("Person", properties={"name": "Keanu Reeves"}, name="p")
    return match(person).returning(person["nationality"].alias("citizenship")).build()


def return_a_missing_property() -> Statement:
    """Return a property that the matched nodes need not have."""
    return match(node(name="n")).returning(name("n")["bornIn"]).build()


def return_distinct_nodes() -> Statement:
    """Return each distinct node reachable from the person."""
    person = node("Person", properties={"name": "Keanu Reeves"}, name="p")
    return match(person.relationship_to(node(name="m"))).returning(name("m")).distinct().build()


def return_a_pattern_comprehension() -> Statement:
    """Return a comparison, a string literal and a named pattern comprehension."""
    movie = node(name="m")
    path = name("p")
    comprehension = pattern_comprehension(path_phrase(movie.relationship_with(node()), variable=path), path)
    return (
        match(node("Movie", name="m", properties={"title": "Man of Tai Chi"}))
        .returning(movie["released"] < 2012, lit("I'm a literal"), comprehension.alias("(m)--()"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/return#setup_example_graph": setup_example_graph,
    "clauses/return#return_a_node": return_a_node,
    "clauses/return#return_the_relationship_type": return_the_relationship_type,
    "clauses/return#return_one_property": return_one_property,
    "clauses/return#return_a_path": return_a_path,
    "clauses/return#return_an_unusual_name": return_an_unusual_name,
    "clauses/return#return_an_aliased_property": return_an_aliased_property,
    "clauses/return#return_a_missing_property": return_a_missing_property,
    "clauses/return#return_distinct_nodes": return_distinct_nodes,
    "clauses/return#return_a_pattern_comprehension": return_a_pattern_comprehension,
}
