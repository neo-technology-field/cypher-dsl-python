"""Public-DSL transcriptions for the DELETE page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page also shows NODETACH DELETE, which the
library does not emit, and the schema and administrative statements it does not build.
"""

from collections.abc import Callable

from cypher_dsl import (
    Builder,
    InTransactions,
    Statement,
    create,
    match,
    name,
    node,
)


def setup_example_graph() -> Statement:
    """Create the people and film the DELETE examples start from."""
    keanu = node("Person", name="keanu", properties={"name": "Keanu Reever"})
    laurence = node("Person", name="laurence", properties={"name": "Laurence Fishburne"})
    carrie = node("Person", name="carrie", properties={"name": "Carrie-Anne Moss"})
    tom = node("Person", name="tom", properties={"name": "Tom Hanks"})
    the_matrix = node("Movie", name="theMatrix", properties={"title": "The Matrix"})
    return create(
        keanu,
        laurence,
        carrie,
        tom,
        the_matrix,
        keanu.relationship_to(the_matrix, "ACTED_IN"),
        laurence.relationship_to(the_matrix, "ACTED_IN"),
        carrie.relationship_to(the_matrix, "ACTED_IN"),
    ).build()


def delete_tom_hanks() -> Statement:
    """Delete the matched person, keeping its relationships for the server to reject."""
    return match(node("Person", properties={"name": "Tom Hanks"}, name="n")).delete(name("n")).build()


def delete_laurence_relationship() -> Statement:
    """Delete one matched relationship and keep both of its nodes."""
    person = node("Person", properties={"name": "Laurence Fishburne"}, name="n")
    return match(person.relationship_to(node(), "ACTED_IN", name="r")).delete(name("r")).build()


def detach_delete_carrie() -> Statement:
    """Delete the matched person together with its relationships."""
    return match(node("Person", properties={"name": "Carrie-Anne Moss"}, name="n")).detach_delete(name("n")).build()


def detach_delete_all() -> Statement:
    """Delete every node and relationship in the graph."""
    return match(node(name="n")).detach_delete(name("n")).build()


def detach_delete_people_in_batches() -> Statement:
    """Delete the people page by page, running one transaction per batch."""
    person = node("Person", name="n")
    body = Builder().detach_delete(name("n"))
    return match(person).call(body, imports=("n",), in_transactions=InTransactions()).build()


def detach_delete_all_in_batches() -> Statement:
    """Delete every node through a batched subquery."""
    body = Builder().detach_delete(name("n"))
    return match(node(name="n")).call(body, imports=("n",), in_transactions=InTransactions()).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/delete#setup_example_graph": setup_example_graph,
    "clauses/delete#delete_tom_hanks": delete_tom_hanks,
    "clauses/delete#delete_laurence_relationship": delete_laurence_relationship,
    "clauses/delete#detach_delete_carrie": detach_delete_carrie,
    "clauses/delete#detach_delete_all": detach_delete_all,
    "clauses/delete#detach_delete_people_in_batches": detach_delete_people_in_batches,
    "clauses/delete#detach_delete_all_in_batches": detach_delete_all_in_batches,
}
