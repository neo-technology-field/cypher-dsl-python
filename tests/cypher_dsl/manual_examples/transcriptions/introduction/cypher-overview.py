"""Public-DSL transcriptions for the Cypher overview page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page is the manual's first walk through a
small film graph, so the example that wires that graph up gets a transcription too.
"""

from collections.abc import Callable

from cypher_dsl import Statement, match, merge, node


def setup_the_matrix() -> Statement:
    """Merge the film, its actor and the credit that joins them."""
    matrix = node("Movie", name="matrix", properties={"title": "The Matrix", "rating": 10})
    keanu = node("Person", name="keanu", properties={"name": "Keanu Reeves"})
    acted_in = node(name="keanu").relationship_to(node(name="matrix"), "ACTED_IN")
    return merge(matrix).merge(keanu).merge(acted_in).build()


def highly_rated_films() -> Statement:
    """Match films and return the titles of those rated above seven."""
    movie = node("Movie", name="movie")
    return match(movie).where(movie["rating"] > 7).returning(movie["title"]).build()


def actors_in_the_matrix() -> Statement:
    """Return the names of the actors credited in The Matrix."""
    actor = node("Actor", name="actor")
    matrix = node("Movie", name="movie", properties={"title": "The Matrix"})
    return match(actor.relationship_to(matrix, "ACTED_IN")).returning(actor["name"]).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "introduction/cypher-overview#setup_the_matrix": setup_the_matrix,
    "introduction/cypher-overview#highly_rated_films": highly_rated_films,
    "introduction/cypher-overview#actors_in_the_matrix": actors_in_the_matrix,
}
