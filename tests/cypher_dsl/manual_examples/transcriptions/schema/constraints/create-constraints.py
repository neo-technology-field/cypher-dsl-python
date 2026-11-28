"""Public-DSL transcriptions for the CREATE CONSTRAINT page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page's own subject, schema management,
is outside the library's scope, so the built entries are the graph setup and the queries
that demonstrate the constraints' effects.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    assign,
    create,
    match,
    node,
)


def create_book() -> Statement:
    """Create a book with its ISBN and title."""
    return create(node("Book", name="book", properties={"isbn": "1449356265", "title": "Graph Databases"})).build()


def create_book_duplicate() -> Statement:
    """Create the same book again, which the unique constraint rejects."""
    return create(node("Book", name="book", properties={"isbn": "1449356265", "title": "Graph Databases"})).build()


def create_sequel_of_relationship() -> Statement:
    """Create two books joined by a SEQUEL_OF relationship."""
    return create(
        node("Book", properties={"title": "Spirit Walker"}).relationship_to(
            node("Book", properties={"title": "Wolf Brother"}),
            "SEQUEL_OF",
            properties={"order": 1, "seriesTitle": "Chronicles of Ancient Darkness"},
        )
    ).build()


def create_author() -> Statement:
    """Create an author with their name and surname."""
    return create(node("Author", name="author", properties={"name": "Virginia Woolf", "surname": "Woolf"})).build()


def create_author_book_relationship() -> Statement:
    """Create an author and a book joined by the WROTE relationship."""
    author = node("Author", name="author", properties={"name": "Emily Brontë", "surname": "Brontë"})
    book = node("Book", name="book", properties={"title": "Wuthering Heights", "isbn": 9789186579296})
    return create(
        author.relationship_to(
            book,
            "WROTE",
            name="wrote",
            properties={"year": 1847, "location": "Haworth, United Kingdom", "published": True},
        )
    ).build()


def create_movie() -> Statement:
    """Create a film with its title."""
    return create(node("Movie", name="movie", properties={"title": "Iron Man"})).build()


def add_part_of_from_movie() -> Statement:
    """Match a film and create its PART_OF relationship to a new franchise."""
    movie = node("Movie", name="movie", properties={"title": "Iron Man"})
    franchise = node("Franchise", name="franchise", properties={"name": "MCU"})
    return (
        match(movie).create(movie.relationship_to(franchise, "PART_OF", name="part", properties={"order": 3})).build()
    )


def create_actor() -> Statement:
    """Create an actor with their first name and surname."""
    return create(node("Actor", name="actor", properties={"firstname": "Keanu", "surname": "Reeves"})).build()


def create_actor_surname() -> Statement:
    """Create an actor holding only a surname, which a node key constraint rejects."""
    return create(node("Actor", name="actor", properties={"surname": "Wood"})).build()


def create_author_surname() -> Statement:
    """Create an author holding only a surname, which a node key constraint rejects."""
    return create(node("Author", name="author", properties={"surname": "Austen"})).build()


def create_actors_knows_relationship() -> Statement:
    """Create two actors joined by the KNOWS relationship."""
    return create(
        node("Actor", properties={"firstname": "Jensen", "surname": "Ackles"}).relationship_to(
            node("Actor", properties={"firstname": "Misha", "surname": "Collins"}),
            "KNOWS",
            properties={"since": 2008, "how": "coworkers", "friend": True},
        )
    ).build()


def add_part_of_from_matched_movie() -> Statement:
    """Match a film and a franchise and create a PART_OF relationship with a string order."""
    movie = node("Movie", name="movie", properties={"title": "Iron Man"})
    franchise = node("Franchise", name="franchise", properties={"name": "MCU"})
    return (
        match(movie, franchise)
        .create(movie.relationship_to(franchise, "PART_OF", name="part", properties={"order": "1"}))
        .build()
    )


def remove_author_name() -> Statement:
    """Match an author and remove their name, which a property existence constraint rejects."""
    author = node("Author", name="author", properties={"name": "Virginia Woolf"})
    return match(author).remove(author["name"]).build()


def remove_actor_firstname() -> Statement:
    """Match an actor and remove their first name, which a node key constraint rejects."""
    actor = node("Actor", name="actor", properties={"firstname": "Keanu", "surname": "Reeves"})
    return match(actor).remove(actor["firstname"]).build()


def set_movie_title_to_number() -> Statement:
    """Match a film and set its title to a number, which a type constraint rejects."""
    movie = node("Movie", name="m", properties={"title": "Iron Man"})
    return match(movie).set_(assign(movie["title"], 13)).build()


def create_duplicate_books() -> Statement:
    """Create two books with the same title, which a unique constraint rejects."""
    return create(
        node("Book", properties={"isbn": "9780393972832", "title": "Moby Dick"}),
        node("Book", properties={"isbn": "9780763630188", "title": "Moby Dick"}),
    ).build()


def find_books_with_same_title() -> Statement:
    """Return every pair of distinct books that share a title."""
    book1 = node("Book", name="book1")
    book2 = node("Book", name="book2")
    distinct = ~(book1.as_expression() == book2.as_expression())
    return match(book1, book2).where((book1["title"] == book2["title"]) & distinct).returning(book1, book2).build()


def find_relationships_without_language() -> Statement:
    """Return every WROTE relationship that holds no language."""
    relationship = node().relationship_with(node(), "WROTE", name="wrote")
    return match(relationship).where(relationship["language"] == None).returning(relationship).build()  # noqa: E711


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "schema/constraints/create-constraints#create_book": create_book,
    "schema/constraints/create-constraints#create_book_duplicate": create_book_duplicate,
    "schema/constraints/create-constraints#create_sequel_of_relationship": create_sequel_of_relationship,
    "schema/constraints/create-constraints#create_author": create_author,
    "schema/constraints/create-constraints#create_author_book_relationship": create_author_book_relationship,
    "schema/constraints/create-constraints#create_movie": create_movie,
    "schema/constraints/create-constraints#add_part_of_from_movie": add_part_of_from_movie,
    "schema/constraints/create-constraints#create_actor": create_actor,
    "schema/constraints/create-constraints#create_actor_surname": create_actor_surname,
    "schema/constraints/create-constraints#create_author_surname": create_author_surname,
    "schema/constraints/create-constraints#create_actors_knows_relationship": create_actors_knows_relationship,
    "schema/constraints/create-constraints#add_part_of_from_matched_movie": add_part_of_from_matched_movie,
    "schema/constraints/create-constraints#remove_author_name": remove_author_name,
    "schema/constraints/create-constraints#remove_actor_firstname": remove_actor_firstname,
    "schema/constraints/create-constraints#set_movie_title_to_number": set_movie_title_to_number,
    "schema/constraints/create-constraints#create_duplicate_books": create_duplicate_books,
    "schema/constraints/create-constraints#find_books_with_same_title": find_books_with_same_title,
    "schema/constraints/create-constraints#find_relationships_without_language": find_relationships_without_language,
}
