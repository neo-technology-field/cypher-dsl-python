"""Public-DSL transcriptions for the query-concepts page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/queries/concepts.json``; these transcriptions do not restate it.
"""

from collections.abc import Callable

from cypher_dsl import (
    Quantifier,
    Statement,
    count,
    match,
    name,
    node,
    path_phrase,
    shortest,
)


def anna_birth_year() -> Statement:
    """Match Anna by name and return her birth year."""
    anna = node("Person", name="n", properties={"name": "Anna"})
    return match(anna).returning(anna["born"].alias("birthYear")).build()


def friends_since_before_2020() -> Statement:
    """Count Anna's friends whose KNOWS relationship started before 2020."""
    anna = node("Person", properties={"name": "Anna"})
    friend = node("Person", name="friend")
    knows = anna.relationship_to(friend, "KNOWS", name="r", predicate=name("r")["since"] < 2020)
    return match(knows).returning(count(name("r")).alias("numberOfFriends")).build()


def younger_connections() -> Statement:
    """List Anna's younger connections over one to five KNOWS relationships."""
    anna = node("Person", name="n", properties={"name": "Anna"})
    friend = node("Person", name="friend", predicate=name("n")["born"] < name("friend")["born"])
    knows = anna.relationship_with(friend, "KNOWS", quantifier=Quantifier.between(1, 5))
    return match(knows).returning(friend["name"].alias("youngerConnections")).distinct().build()


def shortest_path_to_canadian() -> Statement:
    """Bind the shortest path of one or more KNOWS relationships to a Canadian person."""
    anna = node("Person", properties={"name": "Anna"})
    canadian = node("Person", properties={"nationality": "Canadian"})
    knows = anna.relationship_with(canadian, "KNOWS", quantifier=Quantifier.one_or_more())
    path = path_phrase(knows, variable=name("p"), selector=shortest(1))
    return match(path).returning(name("p")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "queries/concepts#anna_birth_year": anna_birth_year,
    "queries/concepts#friends_since_before_2020": friends_since_before_2020,
    "queries/concepts#younger_connections": younger_connections,
    "queries/concepts#shortest_path_to_canadian": shortest_path_to_canadian,
}
