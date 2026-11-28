"""Public-DSL transcriptions for the vector index page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page creates and lists vector indexes and
reads one, so the procedure query inside a MATCH is what the library builds.
"""

from collections.abc import Callable

from cypher_dsl import Statement, match, name, node


def query_similar_films() -> Statement:
    """Read five similar films from the vector index and return their details."""
    movie = node("Movie", properties={"title": "Godfather, The"}, name="m")
    return (
        match(movie)
        .call_procedure("db.index.vector.queryNodes", "moviePlots", 5, movie["embedding"])
        .yielding(name("node").alias("movie"), "score")
        .returning(
            name("movie")["title"].alias("title"),
            name("movie")["plot"].alias("plot"),
            name("score"),
        )
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "indexes/search-indexes/vector-indexes#query_similar_films": query_similar_films,
}
