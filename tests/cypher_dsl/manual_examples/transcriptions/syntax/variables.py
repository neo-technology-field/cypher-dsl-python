"""Public-DSL transcriptions for the syntax/variables page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/syntax/variables.json``; these transcriptions do not restate it. The page
introduces variables, so its only example binds two names and returns one of them.
"""

from collections.abc import Callable

from cypher_dsl import Statement, match, name, node


def match_relationship_into_returned_variable() -> Statement:
    """Match an anonymous outgoing relationship and return the end node's variable."""
    return match(node(name="n").relationship_to(node(name="b"))).returning(name("b")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "syntax/variables#match_relationship_into_returned_variable": match_relationship_into_returned_variable,
}
