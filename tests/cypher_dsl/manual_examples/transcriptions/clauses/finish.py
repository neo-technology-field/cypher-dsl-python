"""Public-DSL transcriptions for the FINISH page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page shows FINISH as the explicit way to end
a query, which the library does not emit because a write clause already finalises.
"""

from collections.abc import Callable

from cypher_dsl import Statement, create, node


def create_person() -> Statement:
    """Create a person and end at the write clause, as FINISH would."""
    return create(node("Person", name="p")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/finish#create_person": create_person,
}
