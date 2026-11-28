"""Public-DSL transcriptions for the conditional expression statements in the Cypher Manual.

Each transcription returns a finalised statement. The page compares the simple ``CASE`` form, which
the transcriptions refuse, with the searched form, which they build.
"""

from collections.abc import Callable

from cypher_dsl import Statement, case, case_when, create, match, node


def setup_example_graph() -> Statement:
    """Create the people and KNOWS relationships the CASE examples query."""
    alice = node("Person", name="alice", properties={"name": "Alice", "age": 38, "eyes": "brown"})
    bob = node("Person", name="bob", properties={"name": "Bob", "age": 25, "eyes": "blue"})
    charlie = node("Person", name="charlie", properties={"name": "Charlie", "age": 53, "eyes": "green"})
    daniel = node("Person", name="daniel", properties={"name": "Daniel", "eyes": "brown"})
    eskil = node("Person", name="eskil", properties={"name": "Eskil", "age": 41, "eyes": "blue"})
    return create(
        alice,
        bob,
        charlie,
        daniel,
        eskil,
        alice.relationship_to(bob, "KNOWS"),
        alice.relationship_to(charlie, "KNOWS"),
        bob.relationship_to(daniel, "KNOWS"),
        charlie.relationship_to(daniel, "KNOWS"),
        bob.relationship_to(eskil, "MARRIED"),
    ).build()


def searched_case_result() -> Statement:
    """Pick a number by testing the person's eyes and age in order."""
    person = node("Person", name="n")
    result = case(
        case_when(person["eyes"] == "blue", 1),
        case_when(person["age"] < 40, 2),
        else_=3,
    )
    return match(person).returning(result.alias("result"), person["eyes"], person["age"]).build()


def searched_case_for_missing_age() -> Statement:
    """Fall back to a sentinel when the age is null."""
    person = node("Person", name="n")
    result = case(case_when(person["age"] == None, -1), else_=person["age"] - 10)  # noqa: E711
    return match(person).returning(person["name"], result.alias("age_10_years_ago")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "expressions/conditional-expressions#setup_example_graph": setup_example_graph,
    "expressions/conditional-expressions#searched_case_result": searched_case_result,
    "expressions/conditional-expressions#searched_case_for_missing_age": searched_case_for_missing_age,
}
