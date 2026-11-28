"""Public-DSL transcriptions for the GQL conformance appendix statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream source in
``data/appendix/gql-conformance/index.json``; these transcriptions do not restate it.
"""

from collections.abc import Callable

from cypher_dsl import Statement, match, node


def tom_hanks_films() -> Statement:
    """Match the films Tom Hanks acted in and return their titles."""
    actor = node("Actor", name="a")
    movie = node("Movie", name="m")
    return (
        match(actor.relationship_to(movie, "ACTED_IN"))
        .where(actor["name"] == "Tom Hanks")
        .returning(movie["title"])
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "appendix/gql-conformance/index#tom_hanks_films": tom_hanks_films,
}
