"""Public-DSL transcriptions for the select-version page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/queries/select-version.json``; these transcriptions do not restate it. The page
also carries statements that pin a Cypher language and a runtime in a query option, which
the transcriptions cannot express per statement.
"""

from collections.abc import Callable

from cypher_dsl import Statement, assign, match, name, node, properties


def node_replaced_from_relationship() -> Statement:
    """Replace a node's property set with the property set of a relationship."""
    order = node("Order", name="n")
    shipped = order.relationship_to(node("Address"), "SHIPPED_TO", name="r")
    return match(shipped).set_(assign(order, name("r"))).build()


def node_replaced_from_properties() -> Statement:
    """Replace a node's property set with the properties a relationship carries."""
    order = node("Order", name="n")
    shipped = order.relationship_to(node("Address"), "SHIPPED_TO", name="r")
    return match(shipped).set_(assign(order, properties(name("r")))).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "queries/select-version#node_replaced_from_relationship": node_replaced_from_relationship,
    "queries/select-version#node_replaced_from_properties": node_replaced_from_properties,
}
