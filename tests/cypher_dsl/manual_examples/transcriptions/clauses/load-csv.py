"""Public-DSL transcriptions for the LOAD CSV page statements in the Cypher Manual.

Each transcription returns a finalised statement. LOAD CSV is not planned, so only the statements
the page gives without it carry a transcription.
"""

from collections.abc import Callable

from cypher_dsl import Statement, match, name, node, set_labels


def add_actor_label() -> Statement:
    """Add the Actor label to every person with an outgoing ACTED_IN relationship."""
    person = node("Person", name="p")
    return (
        match(person.relationship_to(node(), "ACTED_IN"))
        .with_(name("p"))
        .distinct()
        .set_(set_labels(name("p"), "Actor"))
        .build()
    )


def add_actor_label_again() -> Statement:
    """Add the Actor label to every credited person, as the import script repeats it."""
    person = node("Person", name="p")
    return (
        match(person.relationship_to(node(), "ACTED_IN"))
        .with_(name("p"))
        .distinct()
        .set_(set_labels(name("p"), "Actor"))
        .build()
    )


def clear_data() -> Statement:
    """Delete every node and relationship before an import."""
    return match(node(name="n")).detach_delete(name("n")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/load-csv#add_actor_label": add_actor_label,
    "clauses/load-csv#add_actor_label_again": add_actor_label_again,
    "clauses/load-csv#clear_data": clear_data,
}
