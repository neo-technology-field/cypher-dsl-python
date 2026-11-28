"""Public-DSL transcriptions for the combined queries page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page combines whole queries with UNION and
UNION ALL, so the transcriptions compose finalised branches rather than chain clauses.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    asterisk,
    call,
    count,
    create,
    label,
    match,
    name,
    node,
    union,
)


def setup_actors_and_film() -> Statement:
    """Create the actors, director, film and acting credits the later examples read."""
    johnny = node("Actor", name="johnny", properties={"name": "Johnny Depp"})
    sarah = node("Actor", name="sarah", properties={"name": "Sarah Jessica Parker"})
    ed = node(label("Actor") & label("Director"), name="ed", properties={"name": "Ed Wood"})
    film = node("Movie", name="edWoodMovie", properties={"title": "Ed Wood"})
    return create(
        johnny,
        sarah,
        ed,
        film,
        johnny.relationship_to(film, "ACTED_IN"),
        sarah.relationship_to(film, "ACTED_IN"),
    ).build()


def all_actor_and_movie_names() -> Statement:
    """Return every actor name and every film title, keeping duplicates."""
    actors = match(node("Actor", name="n")).returning(name("n")["name"].alias("name"))
    movies = match(node("Movie", name="n")).returning(name("n")["title"].alias("name"))
    return union(actors, movies, all=True).build()


def distinct_actor_and_movie_names() -> Statement:
    """Return actor names and film titles with duplicates removed."""
    actors = match(node("Actor", name="n")).returning(name("n")["name"].alias("name"))
    movies = match(node("Movie", name="n")).returning(name("n")["title"].alias("name"))
    return union(actors, movies).build()


def explicit_distinct_actor_and_movie_names() -> Statement:
    """Return actor names and film titles with duplicates removed by the plain UNION keyword."""
    actors = match(node("Actor", name="n")).returning(name("n")["name"].alias("name"))
    movies = match(node("Movie", name="n")).returning(name("n")["title"].alias("name"))
    return union(actors, movies).build()


def count_actor_and_movie_names_by_call() -> Statement:
    """Count the names a CALL subquery returns from a UNION ALL of actors and films."""
    body = union(
        match(node("Actor", name="a")).returning(name("a")["name"].alias("name")),
        match(node("Movie", name="m")).returning(name("m")["title"].alias("name")),
        all=True,
    )
    return call(body).returning(name("name"), count(asterisk()).alias("count")).order_by(name("count")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "queries/composed-queries/combined-queries#setup_actors_and_film": setup_actors_and_film,
    "queries/composed-queries/combined-queries#all_actor_and_movie_names": all_actor_and_movie_names,
    "queries/composed-queries/combined-queries#distinct_actor_and_movie_names": distinct_actor_and_movie_names,
    "queries/composed-queries/combined-queries#explicit_distinct_actor_and_movie_names": (
        explicit_distinct_actor_and_movie_names
    ),
    "queries/composed-queries/combined-queries#count_actor_and_movie_names_by_call": (
        count_actor_and_movie_names_by_call
    ),
}
