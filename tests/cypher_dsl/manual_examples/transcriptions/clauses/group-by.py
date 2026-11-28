"""Public-DSL transcriptions for the GROUP BY page statements in the Cypher Manual.

Each transcription returns a finalised statement. Every grouped statement declares a release that
supports GROUP BY, so the rendered text selects the ``CYPHER 25`` prefix. The page also shows
the empty grouping, which is not planned, and three statements that fail on purpose.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    create,
    fn,
    match,
    node,
)


def setup_example_graph() -> Statement:
    """Create the people, films and credits the GROUP BY examples query."""
    jessica = node("Person", name="jessica", properties={"name": "Jessica Chastain"})
    james = node("Person", name="james", properties={"name": "James McAvoy"})
    eddie = node("Person", name="eddie", properties={"name": "Eddie Redmayne"})
    miss_sloane = node(
        "Movie", name="missSloane", properties={"title": "Miss Sloane", "genre": "Drama", "rating": 4.5, "year": 2016}
    )
    mollys_game = node(
        "Movie", name="mollysGame", properties={"title": "Molly's Game", "genre": "Drama", "rating": 4.4, "year": 2017}
    )
    dark_phoenix = node(
        "Movie",
        name="darkPhoenix",
        properties={"title": "X-Men: Dark Phoenix", "genre": "Action", "rating": 3.5, "year": 2019},
    )
    it_two = node(
        "Movie", name="it2", properties={"title": "It: Chapter Two", "genre": "Horror", "rating": 3.6, "year": 2019}
    )
    midsommar = node(
        "Movie", name="midsommar", properties={"title": "Midsommar", "genre": "Horror", "rating": 3.6, "year": 2019}
    )
    armageddon = node(
        "Movie",
        name="armageddon",
        properties={"title": "Armageddon Time", "genre": "Drama", "rating": 3.8, "year": 2022},
    )
    good_nurse = node(
        "Movie", name="goodnurse", properties={"title": "The Good Nurse", "genre": "Drama", "rating": 4.2, "year": 2022}
    )
    return create(
        jessica,
        james,
        eddie,
        miss_sloane,
        mollys_game,
        dark_phoenix,
        it_two,
        midsommar,
        armageddon,
        good_nurse,
        jessica.relationship_to(miss_sloane, "ACTED_IN", properties={"role": "Madeline Elizabeth Sloane"}),
        jessica.relationship_to(mollys_game, "ACTED_IN", properties={"role": "Molly Bloom"}),
        jessica.relationship_to(dark_phoenix, "ACTED_IN", properties={"role": "Vuk"}),
        jessica.relationship_to(it_two, "ACTED_IN", properties={"role": "Beverly Marsh"}),
        jessica.relationship_to(armageddon, "ACTED_IN", properties={"role": "Maryanne Trump"}),
        jessica.relationship_to(good_nurse, "ACTED_IN", properties={"role": "Amy Loughren"}),
        james.relationship_to(it_two, "ACTED_IN", properties={"role": "Bill Denbrough"}),
        eddie.relationship_to(good_nurse, "ACTED_IN", properties={"role": "CHarlie Cullen"}),
    ).build()


def by_genre() -> Statement:
    """Average the rating of each genre."""
    movie = node("Movie", name="m")
    return (
        match(movie)
        .returning(movie["genre"].alias("genre"), fn("avg", movie["rating"]).alias("averageRating"))
        .group_by("genre")
        .build()
    )


def by_actor_and_genre() -> Statement:
    """Average each film's rating per actor and genre."""
    person = node("Person", name="p")
    movie = node("Movie", name="m")
    return (
        match(person.relationship_to(movie, "ACTED_IN"))
        .returning(
            person["name"].alias("actor_name"),
            movie["genre"].alias("genre"),
            fn("avg", movie["rating"]).alias("averageRating"),
        )
        .group_by("actor_name", "genre")
        .build()
    )


def by_all() -> Statement:
    """Group by every non-aggregating projection item."""
    person = node("Person", name="p")
    movie = node("Movie", name="m")
    return (
        match(person.relationship_to(movie, "ACTED_IN"))
        .returning(
            person["name"].alias("actor_name"),
            movie["genre"].alias("genre"),
            movie["year"].alias("year"),
            fn("avg", movie["rating"]).alias("averageRating"),
        )
        .group_by_all()
        .build()
    )


def by_actor_and_genre_ordered() -> Statement:
    """Group per actor and genre, then order the groups by genre."""
    person = node("Person", name="p")
    movie = node("Movie", name="m")
    return (
        match(person.relationship_to(movie, "ACTED_IN"))
        .returning(
            person["name"].alias("actor_name"),
            movie["genre"].alias("genre"),
            fn("avg", movie["rating"]).alias("averageRating"),
        )
        .group_by("actor_name", "genre")
        .order_by("genre")
        .build()
    )


def by_year_and_rating() -> Statement:
    """Group films by year and rating without aggregating."""
    movie = node("Movie", name="m")
    return (
        match(movie)
        .returning(movie["year"].alias("year"), movie["rating"].alias("rating"))
        .group_by("year", "rating")
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/group-by#setup_example_graph": setup_example_graph,
    "clauses/group-by#by_genre": by_genre,
    "clauses/group-by#by_actor_and_genre": by_actor_and_genre,
    "clauses/group-by#by_all": by_all,
    "clauses/group-by#by_actor_and_genre_ordered": by_actor_and_genre_ordered,
    "clauses/group-by#by_year_and_rating": by_year_and_rating,
}
