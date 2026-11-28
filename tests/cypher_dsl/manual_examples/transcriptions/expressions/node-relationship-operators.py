"""Public-DSL transcriptions for the node and relationship operator statements in the Cypher Manual.

Each transcription returns a finalised statement. One example introduces a property key through
LET, which the transcriptions do not emit, so it carries no transcription.
"""

from collections.abc import Callable

from cypher_dsl import Statement, concat, create, fn, match, name, node, param


def setup_example_graph() -> Statement:
    """Create the people and WORKS_FOR relationships the examples query."""
    alice = node(
        "Person", name="alice", properties={"firstName": "Alice", "middleName": "Catherine", "lastName": "Baxter"}
    )
    cecil = node(
        "Person", name="cecil", properties={"firstName": "Cecil", "middleName": "David", "lastName": "Ericson"}
    )
    cecilia = node("Person", name="cecilia", properties={"firstName": "Cecilia", "lastName": "Farega"})
    return create(
        alice,
        cecil,
        cecilia,
        cecil.relationship_to(alice, "WORKS_FOR", properties={"since": 2023}),
        cecilia.relationship_to(alice, "WORKS_FOR", properties={"since": 2015}),
    ).build()


def read_one_property() -> Statement:
    """Read one property of each person."""
    person = node("Person", name="p")
    return match(person).returning(person["firstName"].alias("name")).build()


def read_relationship_and_both_endpoints() -> Statement:
    """Read a relationship property and a property of each endpoint."""
    employee = node("Person", name="employee")
    manager = node("Person", name="manager")
    return (
        match(employee.relationship_to(manager, "WORKS_FOR", name="r"))
        .returning(
            employee["firstName"].alias("employee"),
            name("r")["since"].alias("employedSince"),
            manager["firstName"].alias("manager"),
        )
        .build()
    )


def read_a_property_by_parameter_name() -> Statement:
    """Read a property whose key comes from a parameter."""
    person = node("Person", name="p")
    return match(person).returning(person[param("propertyName")].alias("middleName")).build()


def concatenate_three_properties() -> Statement:
    """Join the name parts into one string."""
    person = node("Person", name="p")
    return (
        match(person)
        .returning(
            concat(
                concat(concat(concat(person["firstName"], " "), person["middleName"]), " "),
                person["lastName"],
            ).alias("fullName")
        )
        .build()
    )


def concatenate_with_coalesce() -> Statement:
    """Join the name parts, skipping a missing middle name."""
    person = node("Person", name="p")
    middle = fn("coalesce", concat(" ", person["middleName"]), "")
    return (
        match(person)
        .returning(concat(concat(concat(person["firstName"], middle), " "), person["lastName"]).alias("fullName"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "expressions/node-relationship-operators#setup_example_graph": setup_example_graph,
    "expressions/node-relationship-operators#read_one_property": read_one_property,
    "expressions/node-relationship-operators#read_relationship_and_both_endpoints": (
        read_relationship_and_both_endpoints
    ),
    "expressions/node-relationship-operators#read_a_property_by_parameter_name": read_a_property_by_parameter_name,
    "expressions/node-relationship-operators#concatenate_three_properties": concatenate_three_properties,
    "expressions/node-relationship-operators#concatenate_with_coalesce": concatenate_with_coalesce,
}
