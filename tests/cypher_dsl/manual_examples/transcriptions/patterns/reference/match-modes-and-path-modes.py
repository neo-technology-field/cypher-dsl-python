"""Public-DSL transcriptions for the match modes and path modes page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/patterns/reference/match-modes-and-path-modes.json``; these transcriptions do not
restate it. The two setup statements are ordinary queries, so they get transcriptions too. A
statement carrying a match or path mode has no transcription, because the library renders neither.
"""

from collections.abc import Callable

from cypher_dsl import (
    Quantifier,
    Statement,
    create,
    fn,
    list_comprehension,
    match,
    name,
    node,
    path_phrase,
)


def clear_example_graph() -> Statement:
    """Delete every node and relationship before the page's graph is created."""
    every_node = node(name="n")
    return match(every_node).detach_delete(every_node).build()


def setup_example_graph() -> Statement:
    """Create the four labelled nodes and five relationships the page queries."""
    first = node("A", name="n1", properties={"q": 1})
    second = node("B", name="n2", properties={"q": 2})
    third = node("A", name="n3", properties={"q": 3})
    fourth = node("A", name="n4", properties={"q": 4})
    return create(
        first,
        second,
        third,
        fourth,
        first.relationship_to(second, "R"),
        second.relationship_to(third, "R"),
        third.relationship_to(second, "R"),
        second.relationship_to(fourth, "R"),
        fourth.relationship_to(first, "R"),
    ).build()


def repeated_relationship() -> Statement:
    """Match a path that traverses the same relationship name twice under the default mode."""
    path = name("p")
    chain = node("A").relationship_with(node("B"), name="r").relationship_with(node("A"), name="r")
    quantities = list_comprehension(name("n"), fn("nodes", path), result=name("n")["q"])
    return match(path_phrase(chain, variable=path)).returning(quantities.alias("nodes")).build()


def quantified_chain() -> Statement:
    """Match a path of exactly five relationships out of a B node."""
    path = name("p")
    chain = node("B").relationship_to(node(), quantifier=Quantifier.exactly(5))
    quantities = list_comprehension(name("n"), fn("nodes", path), result=name("n")["q"])
    return match(path_phrase(chain, variable=path)).returning(quantities.alias("nodes")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "patterns/reference/match-modes-and-path-modes#clear_example_graph": clear_example_graph,
    "patterns/reference/match-modes-and-path-modes#setup_example_graph": setup_example_graph,
    "patterns/reference/match-modes-and-path-modes#repeated_relationship": repeated_relationship,
    "patterns/reference/match-modes-and-path-modes#quantified_chain": quantified_chain,
}
