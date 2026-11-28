"""Public-DSL transcriptions for the OPTIONAL MATCH page statements in the Cypher Manual.

Each transcription returns a finalised statement and contrasts OPTIONAL MATCH with a second
MATCH clause over the same pattern.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    create,
    fn,
    match,
    name,
    node,
)


def setup_example_graph() -> Statement:
    """Create the people, films and credits the OPTIONAL MATCH examples query."""
    charlie = node("Person", name="charlie", properties={"name": "Charlie Sheen"})
    martin = node("Person", name="martin", properties={"name": "Martin Sheen"})
    michael = node("Person", name="michael", properties={"name": "Michael Douglas"})
    oliver = node("Person", name="oliver", properties={"name": "Oliver Stone"})
    rob = node("Person", name="rob", properties={"name": "Rob Reiner"})
    wall_street = node("Movie", name="wallStreet", properties={"title": "Wall Street"})
    president = node("Movie", name="thePresident", properties={"title": "The American President"})
    return create(
        charlie,
        martin,
        michael,
        oliver,
        rob,
        wall_street,
        charlie.relationship_to(wall_street, "ACTED_IN"),
        martin.relationship_to(wall_street, "ACTED_IN"),
        michael.relationship_to(wall_street, "ACTED_IN"),
        oliver.relationship_to(wall_street, "DIRECTED"),
        president,
        martin.relationship_to(president, "ACTED_IN"),
        michael.relationship_to(president, "ACTED_IN"),
        rob.relationship_to(president, "DIRECTED"),
        martin.relationship_to(charlie, "FATHER_OF"),
    ).build()


def second_match_drops_the_row() -> Statement:
    """Require a directed relationship in a second MATCH, which drops a missing one."""
    person = node("Person", properties={"name": "Martin Sheen"}, name="a")
    directed = node(name="a").relationship_to(node(), "DIRECTED", name="r")
    return match(person).match(directed).returning(person["name"], name("r")).build()


def optional_second_match() -> Statement:
    """Keep the person row when no directed relationship exists."""
    person = node("Person", properties={"name": "Martin Sheen"}, name="p")
    directed = node(name="p").relationship_to(node(), "DIRECTED", name="r")
    return match(person).optional_match(directed).returning(person["name"], name("r")).build()


def optional_outgoing_from_movie() -> Statement:
    """Keep the film row when nothing is reachable from it."""
    movie = node("Movie", properties={"title": "Wall Street"}, name="a")
    return match(movie).optional_match(node(name="a").relationship_to(node(name="x"))).returning(name("x")).build()


def optional_outgoing_from_person() -> Statement:
    """Keep the person row when nothing is reachable from them."""
    person = node("Person", properties={"name": "Charlie Sheen"}, name="a")
    return match(person).optional_match(node(name="a").relationship_to(node(name="x"))).returning(name("x")).build()


def optional_outgoing_with_null_property() -> Statement:
    """Read a property of an optional name, which is null when nothing matched."""
    movie = node("Movie", properties={"title": "Wall Street"}, name="a")
    return (
        match(movie)
        .optional_match(node(name="a").relationship_to(node(name="x")))
        .returning(name("x"), name("x")["name"])
        .build()
    )


def optional_outgoing_from_person_with_property() -> Statement:
    """Read a property of an optional name for a person."""
    person = node("Person", properties={"name": "Martin Sheen"}, name="a")
    return (
        match(person)
        .optional_match(node(name="a").relationship_to(node(name="x")))
        .returning(name("x"), name("x")["name"])
        .build()
    )


def optional_incoming_credit() -> Statement:
    """Keep the film row when no ACTED_IN relationship points at it."""
    movie = node("Movie", properties={"title": "Wall Street"}, name="a")
    return (
        match(movie)
        .optional_match(node(name="a").relationship_to(node(), "ACTED_IN", name="r"))
        .returning(movie["title"], name("r"))
        .build()
    )


def optional_credit_with_actor_and_type() -> Statement:
    """Keep the film row and read the actor and relationship type when a credit exists."""
    movie = node("Movie", properties={"title": "Wall Street"}, name="a")
    credit = node(name="x").relationship_to(node(name="a"), "ACTED_IN", name="r")
    return (
        match(movie)
        .optional_match(credit)
        .returning(movie["title"], node(name="x")["name"], fn("type", name("r")))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/optional-match#setup_example_graph": setup_example_graph,
    "clauses/optional-match#second_match_drops_the_row": second_match_drops_the_row,
    "clauses/optional-match#optional_second_match": optional_second_match,
    "clauses/optional-match#optional_outgoing_from_movie": optional_outgoing_from_movie,
    "clauses/optional-match#optional_outgoing_from_person": optional_outgoing_from_person,
    "clauses/optional-match#optional_outgoing_with_null_property": optional_outgoing_with_null_property,
    "clauses/optional-match#optional_outgoing_from_person_with_property": optional_outgoing_from_person_with_property,
    "clauses/optional-match#optional_incoming_credit": optional_incoming_credit,
    "clauses/optional-match#optional_credit_with_actor_and_type": optional_credit_with_actor_and_type,
}
