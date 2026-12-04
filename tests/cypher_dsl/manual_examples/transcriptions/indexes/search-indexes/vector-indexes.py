"""Public-DSL transcriptions for the vector index page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page creates and lists vector indexes
and reads one, so the SEARCH statement is built with ``vector_search`` and the procedure
query inside a MATCH with ``call_procedure``. The expected text for a statement that
renders differently lives beside the upstream source in
``data/indexes/search-indexes/vector-indexes.json``.
"""

from collections.abc import Callable

from cypher_dsl import Statement, match, name, node


def search_similar_films() -> Statement:
    """Read five similar films with SEARCH and return their details with the score."""
    source = node("Movie", properties={"title": "Godfather, The"}, name="m")
    movie = node("Movie", name="movie")
    return (
        match(source)
        .match(movie)
        .vector_search("movie", "moviePlots", source["embedding"], 5, score="score")
        .returning(
            movie["title"].alias("title"),
            movie["plot"].alias("plot"),
            name("score"),
        )
        .build()
    )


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
    "indexes/search-indexes/vector-indexes#search_similar_films": search_similar_films,
    "indexes/search-indexes/vector-indexes#query_similar_films": query_similar_films,
}
