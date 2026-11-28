"""Public-DSL transcriptions for the boolean operator statements in the Cypher Manual.

Each transcription returns a finalised statement. Conditions combine with ``&``, ``|``, ``^`` and
``~``, which render as AND, OR, XOR and NOT.
"""

from collections.abc import Callable

from cypher_dsl import Statement, create, match, node


def setup_example_graph() -> Statement:
    """Create the people the boolean examples query."""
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


def _people():
    """Return the person pattern the predicates read."""
    return node("Person", name="n")


def and_predicate() -> Statement:
    """Require both the age and the role."""
    person = _people()
    return (
        match(person)
        .where((person["age"] > 30) & (person["role"] == "Software developer"))
        .returning(person["name"].alias("name"), person["age"].alias("age"), person["role"].alias("role"))
        .build()
    )


def or_predicate() -> Statement:
    """Accept either the age or the role."""
    person = _people()
    return (
        match(person)
        .where((person["age"] < 30) | (person["role"] == "Software developer"))
        .returning(person["name"].alias("name"), person["age"].alias("age"), person["role"].alias("role"))
        .build()
    )


def xor_predicate() -> Statement:
    """Accept exactly one of the age and the role."""
    person = _people()
    return (
        match(person)
        .where((person["age"] > 30) ^ (person["role"] == "Software developer"))
        .returning(person["name"].alias("name"), person["age"].alias("age"), person["role"].alias("role"))
        .build()
    )


def not_predicate() -> Statement:
    """Reject the people whose age is thirty-nine."""
    person = _people()
    return (
        match(person)
        .where(~(person["age"] == 39))
        .returning(person["name"].alias("name"), person["age"].alias("age"))
        .build()
    )


def combined_predicate() -> Statement:
    """Combine every boolean operator in one predicate."""
    person = _people()
    condition = (
        (person["role"] == "Software developer") ^ ((person["age"] > 60) & (person["role"] == "Security engineer"))
    ) | ~((person["role"] == "Director") | (person["name"] == "Eskil"))
    return (
        match(person)
        .where(condition)
        .returning(person["name"].alias("name"), person["age"].alias("age"), person["role"].alias("role"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "expressions/predicates/boolean-operators#setup_example_graph": setup_example_graph,
    "expressions/predicates/boolean-operators#and_predicate": and_predicate,
    "expressions/predicates/boolean-operators#or_predicate": or_predicate,
    "expressions/predicates/boolean-operators#xor_predicate": xor_predicate,
    "expressions/predicates/boolean-operators#not_predicate": not_predicate,
    "expressions/predicates/boolean-operators#combined_predicate": combined_predicate,
}
