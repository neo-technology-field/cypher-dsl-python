"""Public-DSL transcriptions for the casting-data statements in the Cypher Manual.

Each transcription returns a finalised statement. The examples cover explicit casts between numbers,
strings, booleans and lists, including the ``OrNull`` variants that return null instead of
raising.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    assign,
    create,
    fn,
    list_,
    lit,
    match,
    name,
    node,
    to_float,
    to_float_or_null,
    to_integer,
    with_,
)


def setup_people_graph() -> Statement:
    """Create the two people and the KNOWS relationship the page queries."""
    keanu = node("Person", name="keanu", properties={"name": "Keanu Reeves", "age": 58, "active": True})
    carrie_anne = node(
        "Person",
        name="carrieAnne",
        properties={"name": "Carrie-Anne Moss", "age": 55, "active": True},
    )
    return create(
        keanu,
        carrie_anne,
        keanu.relationship_to(carrie_anne, "KNOWS", name="r", properties={"since": 1999}),
    ).build()


def to_float_and_to_integer() -> Statement:
    """Cast an integer property to a float and a string property to an integer."""
    keanu = node("Person", name="keanu", properties={"name": "Keanu Reeves"})
    return match(keanu).returning(to_float(keanu["age"]), to_integer(keanu["name"])).build()


def to_float_of_a_date() -> Statement:
    """Cast a date to a float, which the server rejects."""
    return (
        with_(fn("date", lit({"year": 2023, "month": 5, "day": 2})).alias("d"))
        .returning(to_float(name("d")))
        .build()
    )


def to_float_or_null_of_a_date() -> Statement:
    """Cast a date to a float or null, which returns null for the date."""
    return (
        with_(fn("date", lit({"year": 2023, "month": 5, "day": 2})).alias("d"))
        .returning(to_float_or_null(name("d")))
        .build()
    )


def to_string_list() -> Statement:
    """Cast a mixed list of a string and an integer to a list of strings."""
    keanu = node("Person", name="keanu", properties={"name": "Keanu Reeves"})
    return match(keanu).returning(fn("toStringList", list_(keanu["name"], keanu["age"])).alias("keanuList")).build()


def to_string_on_property_types() -> Statement:
    """Cast an integer, a boolean and a number property to strings."""
    keanu = node("Person", name="keanu", properties={"name": "Keanu Reeves"})
    knows = keanu.relationship_with(node(), "KNOWS", name="r")
    return (
        match(knows)
        .set_(
            assign(keanu["age"], fn("toString", keanu["age"])),
            assign(keanu["active"], fn("toString", keanu["active"])),
            assign(knows["since"], fn("toString", knows["since"])),
        )
        .returning(keanu["age"], keanu["active"], knows["since"])
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "values-and-types/casting-data#setup_people_graph": setup_people_graph,
    "values-and-types/casting-data#to_float_and_to_integer": to_float_and_to_integer,
    "values-and-types/casting-data#to_float_of_a_date": to_float_of_a_date,
    "values-and-types/casting-data#to_float_or_null_of_a_date": to_float_or_null_of_a_date,
    "values-and-types/casting-data#to_string_list": to_string_list,
    "values-and-types/casting-data#to_string_on_property_types": to_string_on_property_types,
}
