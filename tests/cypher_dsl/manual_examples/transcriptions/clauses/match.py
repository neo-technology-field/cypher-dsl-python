"""Public-DSL transcriptions for the MATCH page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/clauses/match.json``; these transcriptions do not restate it. An example that
sets up the manual's graph gets a transcription too, because it is an ordinary query the library
builds.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    call_procedure,
    contains,
    count,
    create,
    desc,
    dynamic_label,
    exists,
    fn,
    label,
    label_any,
    lit,
    match,
    name,
    node,
    param,
    path_phrase,
    type_,
    with_,
)


def setup_example_graph() -> Statement:
    """Create the people and films the MATCH examples query."""
    charlie = node("Person", name="charlie", properties={"name": "Charlie Sheen"}).with_labels("Actor")
    martin = node("Person", name="martin", properties={"name": "Martin Sheen"}).with_labels("Actor")
    michael = node("Person", name="michael", properties={"name": "Michael Douglas"}).with_labels("Actor")
    oliver = node("Person", name="oliver", properties={"name": "Oliver Stone"}).with_labels("Director")
    rob = node("Person", name="rob", properties={"name": "Rob Reiner"}).with_labels("Director")
    wall_street = node("Movie", name="wallStreet", properties={"title": "Wall Street"})
    president = node("Movie", name="thePresident", properties={"title": "The American President"})
    return create(
        charlie,
        martin,
        michael,
        oliver,
        rob,
        wall_street,
        charlie.relationship_to(wall_street, "ACTED_IN", properties={"role": "Bud Fox"}),
        martin.relationship_to(wall_street, "ACTED_IN", properties={"role": "Carl Fox"}),
        michael.relationship_to(wall_street, "ACTED_IN", properties={"role": "Gordon Gekko"}),
        oliver.relationship_to(wall_street, "DIRECTED"),
        president,
        martin.relationship_to(president, "ACTED_IN", properties={"role": "A.J. MacInerney"}),
        michael.relationship_to(president, "ACTED_IN", properties={"role": "President Andrew Shepherd"}),
        rob.relationship_to(president, "DIRECTED"),
    ).build()


def all_nodes() -> Statement:
    """Match every node without a label."""
    return match(node(name="n")).returning("n").build()


def movie_titles() -> Statement:
    """Match films and return their titles."""
    movie = node("Movie", name="movie")
    return match(movie).returning(movie["title"]).build()


def movie_or_person() -> Statement:
    """Match a node with either of two labels."""
    labelled = node(label("Movie") | label("Person"), name="n")
    return match(labelled).returning(labelled["name"].alias("name"), labelled["title"].alias("title")).build()


def not_a_movie() -> Statement:
    """Match a node that does not hold the Movie label and count by label set."""
    labelled = node(~label("Movie"), name="n")
    return match(labelled).returning(fn("labels", labelled).alias("label"), count(labelled).alias("labelCount")).build()


def connected_undirected() -> Statement:
    """Match any node connected to Oliver Stone in either direction."""
    oliver = node("Person", properties={"name": "Oliver Stone"})
    other = node(name="n")
    return match(oliver.relationship_with(other)).returning(name("n").alias("connectedNodes")).build()


def outgoing_movie() -> Statement:
    """Match films one outgoing relationship away from Oliver Stone."""
    oliver = node("Person", properties={"name": "Oliver Stone"})
    movie = node("Movie", name="movie")
    return match(oliver.relationship_to(movie)).returning(movie["title"].alias("movieTitle")).build()


def outgoing_relationship_type() -> Statement:
    """Return the type of every relationship out of Oliver Stone."""
    oliver = node("Person", properties={"name": "Oliver Stone"})
    relationship = node()
    return (
        match(oliver.relationship_to(relationship, name="r")).returning(type_(name("r")).alias("relType")).build()
    )


def acted_in_role() -> Statement:
    """Match the undirected ACTED_IN relationship whose role is Bud Fox."""
    left = node(name="a")
    right = node(name="b")
    acted = left.relationship_with(right, "ACTED_IN", properties={"role": "Bud Fox"})
    return match(acted).returning(left, right).build()


def incoming_actor() -> Statement:
    """Match the actor on an incoming ACTED_IN relationship from a film."""
    movie = node("Movie", properties={"title": "Wall Street"})
    actor = node("Person", name="actor")
    return match(movie.relationship_from(actor, "ACTED_IN")).returning(actor["name"].alias("actor")).build()


def incoming_actor_or_director() -> Statement:
    """Match a person who acted in or directed Wall Street."""
    movie = node("Movie", properties={"title": "Wall Street"})
    person = node("Person", name="person")
    credit = label("ACTED_IN") | label("DIRECTED")
    return match(movie.relationship_from(person, credit)).returning(person["name"].alias("person")).build()


def acted_in_and_directed_by_different_people() -> Statement:
    """Match a film Charlie Sheen acted in and another person directed."""
    charlie = node("Person", properties={"name": "Charlie Sheen"})
    movie = node("Movie", name="movie")
    director = node("Person", name="director")
    chain = charlie.relationship_to(movie, "ACTED_IN").relationship_from(director, "DIRECTED")
    return match(chain).returning(movie["title"].alias("movieTitle"), director["name"].alias("director")).build()


def charlie_films() -> Statement:
    """Filter Charlie Sheen's films by his name."""
    charlie = node("Person", name="charlie")
    movie = node("Movie", name="movie")
    return (
        match(charlie.relationship_to(movie, "ACTED_IN"))
        .where(charlie["name"] == "Charlie Sheen")
        .returning(movie["title"].alias("movieTitle"))
        .build()
    )


def martin_films_not_directed_by_oliver() -> Statement:
    """Exclude films that Oliver Stone directed with an EXISTS subquery."""
    martin = node("Person", name="martin")
    movie = node("Movie", name="movie")
    oliver = node("Person", name="director", properties={"name": "Oliver Stone"})
    directed = match(node(name="movie").relationship_from(oliver, "DIRECTED"))
    return (
        match(martin.relationship_to(movie, "ACTED_IN"))
        .where((martin["name"] == "Martin Sheen") & ~exists(directed))
        .returning(movie["title"].alias("movieTitle"))
        .build()
    )


def films_with_role_parameter() -> Statement:
    """Match a film and role supplied as parameters."""
    movie = node("Movie", properties={"title": param("movieTitle")})
    person = node("Person", name="p")
    acted = movie.relationship_from(person, "ACTED_IN", name="r")
    return (
        match(acted)
        .where(contains(name("r")["role"], param("actorRole")))
        .returning(person["name"].alias("actor"), name("r")["role"].alias("role"))
        .build()
    )


def acted_in_path() -> Statement:
    """Bind the shortest chain of one ACTED_IN relationship to a path variable."""
    path = name("path")
    chain = node().relationship_to(node("Movie", name="movie"), "ACTED_IN")
    return match(path_phrase(chain, variable=path)).returning(path).build()


def wall_street_path() -> Statement:
    """Bind a two-relationship path through Wall Street to a path variable."""
    path = name("path")
    movie = node("Movie", name="movie")
    chain = node("Person").relationship_to(movie, "ACTED_IN").relationship_from(node("Person"), "DIRECTED")
    return match(path_phrase(chain, variable=path)).where(movie["title"] == "Wall Street").returning(path).build()


def actor_and_director() -> Statement:
    """Match the same film in two clauses and return its director and title."""
    martin = node("Person", properties={"name": "Martin Sheen"})
    movie = node("Movie", name="movie")
    director = node("Person", name="director")
    first = match(martin.relationship_to(movie, "ACTED_IN"))
    second = director.relationship_to(node(name="movie"), "DIRECTED")
    return first.match(second).returning(director["name"].alias("director"), movie["title"].alias("movieTitle")).build()


def busiest_actor() -> Statement:
    """Count each actor's films, keep the busiest, and collect the titles."""
    actors = node("Person", name="actors")
    movies = node("Movie", name="movies")
    counted = (
        match(actors.relationship_to(movies, "ACTED_IN"))
        .with_(name("actors"), count(name("movies")).alias("movieCount"))
        .order_by(desc(name("movieCount")))
        .limit(1)
    )
    again = node(name="actors").relationship_to(node(name="movies"), "ACTED_IN")
    return (
        counted.match(again)
        .returning(actors["name"].alias("actor"), name("movieCount"), fn("collect", movies["title"]).alias("movies"))
        .build()
    )


def dynamic_label_list() -> Statement:
    """Use a list bound by WITH as a dynamic label."""
    labels = name("labels")
    directors = node(dynamic_label(labels), name="directors")
    return with_(lit(["Person", "Director"]).alias("labels")).match(directors).returning(directors).build()


def any_label() -> Statement:
    """Match a node whose labels include either name in a list."""
    labelled = node(label_any(lit(["Movie", "Actor"])), name="n")
    return match(labelled).returning(name("n").alias("nodes")).build()


def label_parameter() -> Statement:
    """Use a parameter as the label of a node."""
    movie = node(dynamic_label(param("label")), name="movie")
    return match(movie).returning(movie["title"].alias("movieTitle")).build()


def relationship_types() -> Statement:
    """Build a dynamic relationship type from each procedure output row."""
    relationship_type = name("relationshipType")
    relationship = node().relationship_to(node(), dynamic_label(relationship_type), name="r")
    return (
        call_procedure("db.relationshipTypes")
        .yielding("relationshipType")
        .match(relationship)
        .returning(relationship_type, count(name("r")).alias("relationshipCount"))
        .build()
    )


def actors_and_directors_born_1983() -> Statement:
    """Match actors or directors whose birth year is 1983."""
    person = node(label_any(lit(["Actor", "Director"])), name="p", properties={"birthYear": 1983})
    return match(person).returning(person["name"]).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/match#setup_example_graph": setup_example_graph,
    "clauses/match#all_nodes": all_nodes,
    "clauses/match#movie_titles": movie_titles,
    "clauses/match#movie_or_person": movie_or_person,
    "clauses/match#not_a_movie": not_a_movie,
    "clauses/match#connected_undirected": connected_undirected,
    "clauses/match#outgoing_movie": outgoing_movie,
    "clauses/match#outgoing_relationship_type": outgoing_relationship_type,
    "clauses/match#acted_in_role": acted_in_role,
    "clauses/match#incoming_actor": incoming_actor,
    "clauses/match#incoming_actor_or_director": incoming_actor_or_director,
    "clauses/match#acted_in_and_directed_by_different_people": acted_in_and_directed_by_different_people,
    "clauses/match#charlie_films": charlie_films,
    "clauses/match#martin_films_not_directed_by_oliver": martin_films_not_directed_by_oliver,
    "clauses/match#films_with_role_parameter": films_with_role_parameter,
    "clauses/match#acted_in_path": acted_in_path,
    "clauses/match#wall_street_path": wall_street_path,
    "clauses/match#actor_and_director": actor_and_director,
    "clauses/match#busiest_actor": busiest_actor,
    "clauses/match#dynamic_label_list": dynamic_label_list,
    "clauses/match#any_label": any_label,
    "clauses/match#label_parameter": label_parameter,
    "clauses/match#relationship_types": relationship_types,
    "clauses/match#actors_and_directors_born_1983": actors_and_directors_born_1983,
}
