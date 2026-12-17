"""Public-DSL transcriptions for the LIMIT page statements in the Cypher Manual.

Each transcription returns a finalised statement. LIMIT and SKIP belong to a WITH or RETURN
projection, so the page's two statements that attach them to MATCH carry no transcription.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    assign,
    create,
    fn,
    match,
    name,
    node,
    to_integer,
)


def setup_example_graph() -> Statement:
    """Create the people and KNOWS relationships the LIMIT examples query."""
    andy = node("Person", name="andy", properties={"name": "Andy"})
    bernard = node("Person", name="bernard", properties={"name": "Bernard"})
    charlotte = node("Person", name="charlotte", properties={"name": "Charlotte"})
    david = node("Person", name="david", properties={"name": "David"})
    erika = node("Person", name="erika", properties={"name": "Erika"})
    return create(
        andy,
        bernard,
        charlotte,
        david,
        erika,
        andy.relationship_to(bernard, "KNOWS"),
        andy.relationship_to(charlotte, "KNOWS"),
        andy.relationship_to(david, "KNOWS"),
        andy.relationship_to(erika, "KNOWS"),
    ).build()


def first_three_by_name() -> Statement:
    """Return three names in ascending order."""
    row = name("n")
    return match(node(name="n")).returning(row["name"]).order_by(row["name"]).limit(3).build()


def limit_by_expression() -> Statement:
    """Limit by an expression that computes a random count."""
    row = name("n")
    return (
        match(node(name="n"))
        .returning(row["name"])
        .order_by(row["name"])
        .limit(1 + to_integer(3 * fn("rand")))
        .build()
    )


def create_and_return_nothing() -> Statement:
    """Create a node and ask for no rows back."""
    created = node(name="n")
    return create(created).returning(name("n")).limit(0).build()


def set_then_return_nothing() -> Statement:
    """Update a matched node and ask for no rows back."""
    updated = node(name="n", properties={"name": "A"})
    return match(updated).set_(assign(updated["age"], 60)).returning(name("n")).limit(0).build()


def lock_one_person() -> Statement:
    """Pick one person by name, lock it, then list the names again."""
    row = name("n")
    return (
        match(node(name="n"))
        .with_(row)
        .order_by(row["name"])
        .limit(1)
        .set_(assign(row["locked"], True))
        .returning(row)
        .order_by(row["name"])
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/limit#setup_example_graph": setup_example_graph,
    "clauses/limit#first_three_by_name": first_three_by_name,
    "clauses/limit#limit_by_expression": limit_by_expression,
    "clauses/limit#create_and_return_nothing": create_and_return_nothing,
    "clauses/limit#set_then_return_nothing": set_then_return_nothing,
    "clauses/limit#lock_one_person": lock_one_person,
}
