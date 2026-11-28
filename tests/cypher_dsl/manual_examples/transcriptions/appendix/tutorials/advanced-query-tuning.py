"""Public-DSL transcriptions for the advanced query tuning tutorial statements in the Cypher Manual.

Each transcription returns a finalised statement. The page is mostly a narrative around loading
CSV files and reading execution plans, so only the index wait and the counted film query
carry a transcription.
"""

from collections.abc import Callable

from cypher_dsl import Statement, call_procedure, count, match, node, starts_with


def await_indexes() -> Statement:
    """Call the procedure that waits for index population."""
    return call_procedure("db.awaitIndexes").build()


def tom_films_count() -> Statement:
    """Count the films each person whose name starts with Tom acted in."""
    person = node("Person", name="p")
    movie = node("Movie", name="m")
    return (
        match(person.relationship_to(movie, "ACTED_IN"))
        .where(starts_with(person["name"], "Tom"))
        .returning(person["name"].alias("name"), count(movie).alias("count"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "appendix/tutorials/advanced-query-tuning#await_indexes": await_indexes,
    "appendix/tutorials/advanced-query-tuning#tom_films_count": tom_films_count,
}
