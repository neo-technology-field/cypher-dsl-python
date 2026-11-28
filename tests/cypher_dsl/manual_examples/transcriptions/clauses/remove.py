"""Public-DSL transcriptions for the REMOVE page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page's loop over property keys uses FOREACH,
which is not planned, so it carries no transcription.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    create,
    dynamic_label,
    fn,
    match,
    name,
    node,
    set_labels,
)


def setup_example_graph() -> Statement:
    """Create the three people and their KNOWS relationships."""
    andy = node("Swedish", name="a", properties={"name": "Andy", "age": 36, "propTestValue1": 42})
    timothy = node("Swedish", name="t", properties={"name": "Timothy", "age": 25, "propTestValue2": 42})
    peter = node("German", name="p", properties={"name": "Peter", "age": 34}).with_labels("Swedish")
    return create(
        andy,
        timothy,
        peter,
        andy.relationship_to(timothy, "KNOWS"),
        andy.relationship_to(peter, "KNOWS"),
    ).build()


def remove_age() -> Statement:
    """Remove one property and read it back."""
    person = node(properties={"name": "Andy"}, name="a")
    return match(person).remove(person["age"]).returning(person["name"], person["age"]).build()


def remove_one_label() -> Statement:
    """Remove one label from a matched node."""
    person = node(properties={"name": "Peter"}, name="n")
    return (
        match(person)
        .remove(set_labels(name("n"), "German"))
        .returning(name("n")["name"], fn("labels", name("n")))
        .build()
    )


def remove_a_label_from_unwound_list() -> Statement:
    """Remove the label each unwound label name refers to."""
    person = node(properties={"name": "Peter"}, name="n")
    return (
        match(person)
        .unwind(fn("labels", name("n")), name("label"))
        .remove(set_labels(name("n"), dynamic_label(name("label"))))
        .returning(name("n")["name"], fn("labels", name("n")))
        .build()
    )


def remove_two_labels() -> Statement:
    """Remove two labels from a matched node in one REMOVE."""
    person = node(properties={"name": "Peter"}, name="n")
    return (
        match(person)
        .remove(set_labels(name("n"), "German", "Swedish"))
        .returning(name("n")["name"], fn("labels", name("n")))
        .build()
    )


def remove_dynamic_labels() -> Statement:
    """Remove every label the node holds."""
    person = node(properties={"name": "Peter"}, name="n")
    return (
        match(person)
        .remove(set_labels(name("n"), dynamic_label(fn("labels", name("n")))))
        .returning(name("n")["name"], fn("labels", name("n")))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/remove#setup_example_graph": setup_example_graph,
    "clauses/remove#remove_age": remove_age,
    "clauses/remove#remove_one_label": remove_one_label,
    "clauses/remove#remove_a_label_from_unwound_list": remove_a_label_from_unwound_list,
    "clauses/remove#remove_two_labels": remove_two_labels,
    "clauses/remove#remove_dynamic_labels": remove_dynamic_labels,
}
