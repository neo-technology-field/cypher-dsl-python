"""Public-DSL transcriptions for the list operator statements in the Cypher Manual.

Each transcription returns a finalised statement. Membership renders with ``in_`` and the
quantified list predicates with ``all_`` and ``any_``.
"""

from collections.abc import Callable

from cypher_dsl import Statement, all_, any_, create, fn, in_, lit, match, name, node, returning, with_


def setup_example_graph() -> Statement:
    """Create the people the list examples query."""
    alice = node(
        "Person",
        name="alice",
        properties={"name": "Alice", "age": 65, "role": "Project manager", "email": "alice@company.com"},
    )
    cecil = node(
        "Person",
        name="cecil",
        properties={"name": "Cecil", "age": 25, "role": "Software developer", "email": "cecil@private.se"},
    )
    cecilia = node("Person", name="cecilia", properties={"name": "Cecilia", "age": 31, "role": "Software developer"})
    charlie = node("Person", name="charlie", properties={"name": "Charlie", "age": 61, "role": "Security engineer"})
    daniel = node(
        "Person",
        name="daniel",
        properties={"name": "Daniel", "age": 39, "role": "Director", "email": "daniel@company.com"},
    )
    eskil = node(
        "Person", name="eskil", properties={"name": "Eskil", "age": 39, "role": "CEO", "email": "eskil@company.com"}
    )
    return create(alice, cecil, cecilia, charlie, daniel, eskil).build()


def membership_in_a_literal_list() -> Statement:
    """Keep the people whose role is one of two values."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(in_(person["role"], lit(["Software developer", "Project manager"])))
        .returning(person["name"].alias("name"), person["role"].alias("role"))
        .build()
    )


def membership_in_a_bound_list() -> Statement:
    """Keep the people whose role is in a list bound by WITH."""
    person = node("Person", name="p")
    return (
        match(person)
        .with_(person, lit(["Software developer", "CEO"]).alias("roles"))
        .where(in_(person["role"], name("roles")))
        .returning(person["name"].alias("name"), person["role"].alias("role"))
        .build()
    )


def membership_through_two_query_parts() -> Statement:
    """Filter people by a name list and by the roles those people hold."""
    return (
        with_(lit(["Cecil", "Eskil"]).alias("names"))
        .match(node("Person", name="ce"))
        .where(in_(name("ce")["name"], name("names")))
        .with_(fn("collect", name("ce")["role"]).alias("roles"), name("names"))
        .match(node("Person", name="p"))
        .where(in_(name("p")["role"], name("roles")) & ~in_(name("p")["name"], name("names")))
        .returning(name("p")["name"].alias("name"), name("p")["role"].alias("role"))
        .build()
    )


def membership_of_a_collected_list() -> Statement:
    """Test a value against the list a projection collects."""
    person = node("Person", name="p")
    return (
        match(person)
        .with_(fn("collect", person["age"]).alias("allAges"))
        .returning(in_(39, name("allAges")).alias("listWithDuplicates"))
        .build()
    )


def null_membership() -> Statement:
    """Test null against a list holding null, and a value against null."""
    return returning(
        in_(lit(None), lit([1, 2, None])).alias("nullInList"),
        in_(123, lit(None)).alias("valueInNull"),
    ).build()


def quantified_any() -> Statement:
    """Test whether any element of a list is null."""
    condition = any_(name("x"), lit([1, 2, None]), name("x") == None)  # noqa: E711
    return returning(condition.alias("containsNull")).build()


def missing_list_in_nested_list() -> Statement:
    """Test a list absent from a list of lists."""
    return returning(in_(lit([0, 2]), lit([[1, 2], [3, 4]])).alias("listInNestedList")).build()


def present_list_in_nested_list() -> Statement:
    """Test a list present in a list of lists."""
    return returning(in_(lit([3, 4]), lit([[1, 2], [3, 4]])).alias("listInNestedList")).build()


def a_prefix_is_not_an_element() -> Statement:
    """Test a list that is no element of a list of lists."""
    return returning(in_(lit([1]), lit([[1, 2], [3, 4]])).alias("listInNestedTest")).build()


def every_element_in_the_list() -> Statement:
    """Test whether every element of one list appears in another."""
    return (
        with_(lit([1, 3, 4]).alias("sub"), lit([3, 5, 1, 7, 6, 2, 8, 4]).alias("list"))
        .returning(all_(name("x"), name("sub"), in_(name("x"), name("list"))).alias("subInList"))
        .build()
    )


def an_element_outside_the_list() -> Statement:
    """Test a list whose last element is absent from the other."""
    return (
        with_(lit([1, 3, 9]).alias("sub"), lit([3, 5, 1, 7, 6, 2, 8, 4]).alias("list"))
        .returning(all_(name("x"), name("sub"), in_(name("x"), name("list"))).alias("subInList"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "expressions/predicates/list-operators#setup_example_graph": setup_example_graph,
    "expressions/predicates/list-operators#membership_in_a_literal_list": membership_in_a_literal_list,
    "expressions/predicates/list-operators#membership_in_a_bound_list": membership_in_a_bound_list,
    "expressions/predicates/list-operators#membership_through_two_query_parts": membership_through_two_query_parts,
    "expressions/predicates/list-operators#membership_of_a_collected_list": membership_of_a_collected_list,
    "expressions/predicates/list-operators#null_membership": null_membership,
    "expressions/predicates/list-operators#quantified_any": quantified_any,
    "expressions/predicates/list-operators#missing_list_in_nested_list": missing_list_in_nested_list,
    "expressions/predicates/list-operators#present_list_in_nested_list": present_list_in_nested_list,
    "expressions/predicates/list-operators#a_prefix_is_not_an_element": a_prefix_is_not_an_element,
    "expressions/predicates/list-operators#every_element_in_the_list": every_element_in_the_list,
    "expressions/predicates/list-operators#an_element_outside_the_list": an_element_outside_the_list,
}
