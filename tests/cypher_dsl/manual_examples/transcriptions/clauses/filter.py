"""Public-DSL transcriptions for the FILTER page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page compares FILTER with WHERE and with a
pattern predicate, so the buildable examples use the WHERE forms the library supports.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    create,
    lit,
    name,
    node,
    unwind,
    with_,
)


def setup_example_graph() -> Statement:
    """Create the people and KNOWS relationships the FILTER examples query."""
    andy = node("Swedish", name="andy", properties={"name": "Andy", "age": 36}).with_labels("Person")
    timothy = node("Person", name="timothy", properties={"name": "Timothy", "age": 38})
    peter = node("Person", name="peter", properties={"name": "Peter", "age": 35})
    lisa = node("Person", name="lisa", properties={"name": "Lisa", "age": 48})
    john = node("Person", name="john", properties={"name": "John", "age": 40})
    susan = node("Person", name="susan", properties={"name": "Susan", "age": 32})
    return create(
        andy,
        timothy,
        peter,
        lisa,
        john,
        susan,
        andy.relationship_to(timothy, "KNOWS", properties={"since": 2012}),
        andy.relationship_to(peter, "KNOWS", properties={"since": 1999}),
        peter.relationship_to(lisa, "KNOWS", properties={"since": 2005}),
        lisa.relationship_to(john, "KNOWS", properties={"since": 2010}),
        john.relationship_to(susan, "KNOWS", properties={"since": 2021}),
    ).build()


def optional_match_with_where() -> Statement:
    """Keep rows without a match and filter the optional pattern in WHERE."""
    row = name("ageValue")
    person = node("Person", name="p")
    return (
        unwind(lit([32, 37, 40]), row)
        .optional_match(person)
        .where(person["age"] == row)
        .returning(person["name"].alias("name"), person["age"].alias("age"))
        .build()
    )


def pattern_predicates_with_where() -> Statement:
    """Filter both ends of a KNOWS pattern through inline WHERE predicates."""
    left = node("Person", name="a", predicate=name("a")["name"] == "Andy")
    right = node("Person", name="b", predicate=name("b")["age"] > name("minAge"))
    return (
        with_(lit(35).alias("minAge"))
        .match(left.relationship_to(right, "KNOWS"))
        .returning(right["name"].alias("name"))
        .build()
    )


def unwind_then_with_then_where() -> Statement:
    """Filter unwound rows through a WHERE on the WITH that follows them."""
    row = name("x")
    return unwind(lit([1, 2, 3, 4, 5, 6]), row).with_(row).where(row > 2).returning(row).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/filter#setup_example_graph": setup_example_graph,
    "clauses/filter#optional_match_with_where": optional_match_with_where,
    "clauses/filter#pattern_predicates_with_where": pattern_predicates_with_where,
    "clauses/filter#unwind_then_with_then_where": unwind_then_with_then_where,
}
