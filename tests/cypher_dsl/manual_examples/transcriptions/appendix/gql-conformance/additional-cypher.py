"""Public-DSL transcriptions for the additional GQL conformance statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/appendix/gql-conformance/additional-cypher.json``; these transcriptions do not
restate it. The table rows that state a pattern without a clause to finish it are not
statements and carry no transcription.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    assign,
    dynamic_label,
    match,
    name,
    node,
    param,
    set_labels,
)


def dynamic_property_write() -> Statement:
    """Assign a property whose key and value both come from parameters."""
    bound = node(name="n")
    return match(bound).set_(assign(name("n")[param("key")], param("value"))).build()


def dynamic_label_write() -> Statement:
    """Add a label whose name comes from a property of the node."""
    labelled = node("Label", name="n")
    return match(labelled).set_(set_labels(labelled, dynamic_label(labelled["property"]))).build()


def dynamic_label_remove() -> Statement:
    """Remove a label whose name comes from a parameter."""
    labelled = node(properties={"name": "Peter"}, name="n")
    return match(labelled).remove(set_labels(labelled, dynamic_label(param("label")))).build()


def dynamic_label_remove_again() -> Statement:
    """Remove a dynamically named label from a node selected by its name."""
    labelled = node(properties={"name": "Peter"}, name="n")
    return match(labelled).remove(set_labels(labelled, dynamic_label(param("label")))).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "appendix/gql-conformance/additional-cypher#dynamic_property_write": dynamic_property_write,
    "appendix/gql-conformance/additional-cypher#dynamic_label_write": dynamic_label_write,
    "appendix/gql-conformance/additional-cypher#dynamic_label_remove": dynamic_label_remove,
    "appendix/gql-conformance/additional-cypher#dynamic_label_remove_again": dynamic_label_remove_again,
}
