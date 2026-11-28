"""Public-DSL transcriptions for the path pattern expression statements in the Cypher Manual.

Each transcription returns a finalised statement. A path pattern is a predicate, so it filters in
WHERE, combines with the boolean operators and projects under a negation.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    create,
    exists,
    has_label,
    match,
    name,
    node,
    path_pattern,
    returning,
)


def setup_example_graph() -> Statement:
    """Create the people and WORKS_FOR relationships the examples query."""
    alice = node("Person", name="alice", properties={"name": "Alice", "age": 65, "role": "Project manager"})
    cecil = node("Person", name="cecil", properties={"name": "Cecil", "age": 25, "role": "Software developer"})
    cecilia = node("Person", name="cecilia", properties={"name": "Cecilia", "age": 31, "role": "Software developer"})
    return create(
        alice,
        cecil,
        cecilia,
        cecil.relationship_to(alice, "WORKS_FOR", properties={"since": 2023}),
        cecilia.relationship_to(alice, "WORKS_FOR", properties={"since": 2015}),
    ).build()


def works_for_alice() -> Statement:
    """Keep the employees who work for Alice."""
    employee = node("Person", name="employee")
    works_for = employee.relationship_to(node("Person", properties={"name": "Alice"}), "WORKS_FOR")
    return match(employee).where(path_pattern(works_for)).returning(employee["name"].alias("employee")).build()


def works_for_alice_and_is_not_cecil() -> Statement:
    """Combine a path pattern with a comparison."""
    employee = node("Person", name="employee")
    works_for = employee.relationship_to(node("Person", properties={"name": "Alice"}), "WORKS_FOR")
    condition = ~(employee["name"] == "Cecil") & path_pattern(works_for)
    return match(employee).where(condition).returning(employee["name"].alias("employee")).build()


def negated_pattern_in_a_projection() -> Statement:
    """Project the negation of a path pattern."""
    chain = node("Person", properties={"name": "Alice"}).relationship_from(
        node("Person"), "WORKS_FOR", properties={"since": 2023}
    )
    return returning((~path_pattern(chain)).alias("patternCheck")).build()


def exists_pattern_in_a_projection() -> Statement:
    """Project an existential test over a path pattern."""
    chain = node("Person").relationship_to(
        node("Person", properties={"name": "Alice"}), "WORKS_FOR", properties={"since": 2023}
    )
    return returning(exists(chain).alias("patternCheck")).build()


def label_test_in_where_and_projection() -> Statement:
    """Test one label both as the filter and as a projected value."""
    employee = node("Person", name="employee")
    person = node(name="p")
    return (
        match(employee.relationship_to(person, "WORKS_FOR"))
        .where(has_label(person, "Person"))
        .returning(employee["name"].alias("employee"), has_label(person, "Person").alias("workForAPeron"))
        .build()
    )


def label_test_in_both_positions() -> Statement:
    """Test one label as a predicate and as a projection."""
    employee = node("Person", name="employee")
    person = node(name="p")
    return (
        match(employee.relationship_to(person, "WORKS_FOR"))
        .where(has_label(person, "Person"))
        .returning(employee["name"].alias("employee"), has_label(name("p"), "Person").alias("workForAPerson"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "expressions/predicates/path-pattern-expressions#setup_example_graph": setup_example_graph,
    "expressions/predicates/path-pattern-expressions#works_for_alice": works_for_alice,
    "expressions/predicates/path-pattern-expressions#works_for_alice_and_is_not_cecil": (
        works_for_alice_and_is_not_cecil
    ),
    "expressions/predicates/path-pattern-expressions#negated_pattern_in_a_projection": negated_pattern_in_a_projection,
    "expressions/predicates/path-pattern-expressions#exists_pattern_in_a_projection": exists_pattern_in_a_projection,
    "expressions/predicates/path-pattern-expressions#label_test_in_where_and_projection": (
        label_test_in_where_and_projection
    ),
    "expressions/predicates/path-pattern-expressions#label_test_in_both_positions": label_test_in_both_positions,
}
