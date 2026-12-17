"""Public-DSL transcriptions for the SKIP page statements in the Cypher Manual.

Each transcription returns a finalised statement. SKIP belongs to a WITH or RETURN projection, so
the page's statements that attach it to MATCH carry no transcription.
"""

from collections.abc import Callable

from cypher_dsl import Statement, create, fn, match, name, node, to_integer


def setup_example_graph() -> Statement:
    """Create the people and KNOWS relationships the SKIP examples query."""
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


def skip_three() -> Statement:
    """Return every name after the first three in order."""
    row = name("n")
    return match(node(name="n")).returning(row["name"]).order_by(row["name"]).skip(3).build()


def skip_one_limit_two() -> Statement:
    """Return two names after the first one in order."""
    row = name("n")
    return match(node(name="n")).returning(row["name"]).order_by(row["name"]).skip(1).limit(2).build()


def skip_by_expression() -> Statement:
    """Skip a count computed from a random number."""
    row = name("n")
    return (
        match(node(name="n"))
        .returning(row["name"])
        .order_by(row["name"])
        .skip(1 + to_integer(3 * fn("rand")))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/skip#setup_example_graph": setup_example_graph,
    "clauses/skip#skip_three": skip_three,
    "clauses/skip#skip_one_limit_two": skip_one_limit_two,
    "clauses/skip#skip_by_expression": skip_by_expression,
}
