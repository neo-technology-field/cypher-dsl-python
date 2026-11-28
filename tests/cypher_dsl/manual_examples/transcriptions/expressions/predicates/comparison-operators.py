"""Public-DSL transcriptions for the comparison operator statements in the Cypher Manual.

Each transcription returns a finalised statement, including the two null tests and the deprecated
``PROPERTY_EXISTS`` form the page compares with ``IS NOT NULL``.
"""

from collections.abc import Callable

from cypher_dsl import Statement, create, fn, match, node, raw


def setup_example_graph() -> Statement:
    """Create the people the comparison examples query."""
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


def equality() -> Statement:
    """Compare the role for equality."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(person["role"] == "Software developer")
        .returning(person["name"].alias("name"), person["role"].alias("role"))
        .build()
    )


def inequality() -> Statement:
    """Compare the role for inequality."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(person["role"] != "Software developer")
        .returning(person["name"].alias("name"), person["role"].alias("role"))
        .build()
    )


def less_than() -> Statement:
    """Keep the people younger than thirty-nine."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(person["age"] < 39)
        .returning(person["name"].alias("name"), person["age"].alias("age"))
        .build()
    )


def less_than_or_equal() -> Statement:
    """Keep the people at most thirty-nine."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(person["age"] <= 39)
        .returning(person["name"].alias("name"), person["age"].alias("age"))
        .build()
    )


def greater_than() -> Statement:
    """Keep the people older than thirty-nine."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(person["age"] > 39)
        .returning(person["name"].alias("name"), person["age"].alias("age"))
        .build()
    )


def greater_than_or_equal() -> Statement:
    """Keep the people at least thirty-nine."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(person["age"] >= 39)
        .returning(person["name"].alias("name"), person["age"].alias("age"))
        .build()
    )


def is_null() -> Statement:
    """Keep the people without an email address."""
    person = node("Person", name="n")
    return match(person).where(person["email"] == None).returning(person["name"].alias("name")).build()  # noqa: E711


def is_not_null() -> Statement:
    """Keep the people with an email address."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(person["email"] != None)  # noqa: E711
        .returning(person["name"].alias("name"), person["email"].alias("email"))
        .build()
    )


def is_not_null_again() -> Statement:
    """Keep the people with an email address, as the page repeats it after the deprecated form."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(person["email"] != None)  # noqa: E711
        .returning(person["name"].alias("name"), person["email"].alias("email"))
        .build()
    )


def property_exists() -> Statement:
    """Keep the people with an email address through the deprecated form."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(fn("PROPERTY_EXISTS", person, raw("email")))
        .returning(person["name"].alias("name"), person["email"].alias("email"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "expressions/predicates/comparison-operators#setup_example_graph": setup_example_graph,
    "expressions/predicates/comparison-operators#equality": equality,
    "expressions/predicates/comparison-operators#inequality": inequality,
    "expressions/predicates/comparison-operators#less_than": less_than,
    "expressions/predicates/comparison-operators#less_than_or_equal": less_than_or_equal,
    "expressions/predicates/comparison-operators#greater_than": greater_than,
    "expressions/predicates/comparison-operators#greater_than_or_equal": greater_than_or_equal,
    "expressions/predicates/comparison-operators#is_null": is_null,
    "expressions/predicates/comparison-operators#is_not_null": is_not_null,
    "expressions/predicates/comparison-operators#is_not_null_again": is_not_null_again,
    "expressions/predicates/comparison-operators#property_exists": property_exists,
}
