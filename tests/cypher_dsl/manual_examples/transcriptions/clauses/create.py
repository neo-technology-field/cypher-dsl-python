"""Public-DSL transcriptions for the CREATE page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page also shows two statements that fail on
purpose, a CREATE label expression, and INSERT; those carry no transcription.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    assign,
    create,
    dynamic_label,
    fn,
    length,
    match,
    merge,
    name,
    node,
    param,
    path_phrase,
    type_,
    unwind,
)


def create_two_people() -> Statement:
    """Create two people, each with two labels."""
    charlie = node("Person", name="charlie", properties={"name": "Charlie Sheen"}).with_labels("Actor")
    oliver = node("Person", name="oliver", properties={"name": "Oliver Stone"}).with_labels("Director")
    return create(charlie, oliver).build()


def create_credited_film() -> Statement:
    """Create a film with one actor and one director around it."""
    charlie = node("Person", name="charlie", properties={"name": "Charlie Sheen"}).with_labels("Actor")
    wall_street = node("Movie", name="wallStreet", properties={"title": "Wall Street"})
    oliver = node("Person", name="oliver", properties={"name": "Oliver Stone"}).with_labels("Director")
    chain = charlie.relationship_to(wall_street, "ACTED_IN", properties={"role": "Bud Fox"}).relationship_from(
        oliver, "DIRECTED"
    )
    return create(chain).build()


def create_two_identical_people() -> Statement:
    """Create the same anonymous person twice in two CREATE clauses."""
    return (
        create(node("Person", properties={"name": "Alice"}))
        .create(node("Person", properties={"name": "Alice"}))
        .build()
    )


def merge_two_identical_people() -> Statement:
    """Merge the same anonymous person twice in two MERGE clauses."""
    return merge(node("Person", properties={"name": "John"})).merge(node("Person", properties={"name": "John"})).build()


def create_film_from_matched_people() -> Statement:
    """Create a film around two people matched in the previous clause."""
    charlie = node("Person", name="charlie", properties={"name": "Charlie Sheen"})
    oliver = node("Person", name="oliver", properties={"name": "Oliver Stone"})
    wall_street = node("Movie", name="wallStreet", properties={"title": "Wall Street"})
    chain = charlie.relationship_to(wall_street, "ACTED_IN", properties={"role": "Bud Fox"}).relationship_from(
        node(name="oliver"), "DIRECTED"
    )
    return match(charlie, oliver).create(chain).build()


def create_path_with_two_films() -> Statement:
    """Create a path variable over two films and return its length."""
    charlie = node("Person", name="charlie", properties={"name": "Charlie Sheen"}).with_labels("Actor")
    wall_street = node("Movie", name="wallStreet", properties={"title": "Wall Street"})
    oliver = node("Person", name="oliver", properties={"name": "Oliver Stone"}).with_labels("Director")
    michael = node("Person", name="michael", properties={"name": "Michael Douglas"}).with_labels("Actor")
    credited = charlie.relationship_to(wall_street, "ACTED_IN", properties={"role": "Bud Fox"}).relationship_from(
        oliver, "DIRECTED"
    )
    second = node(name="wallStreet").relationship_from(michael, "ACTED_IN", properties={"role": "Gordon Gekko"})
    return create(path_phrase(credited, variable=name("p")), second).returning(length(name("p"))).build()


def create_person_from_filtered_name() -> Statement:
    """Create a person whose name and age come from a matched row and a parameter."""
    person = node("Person", name="person")
    another = node(
        "Person",
        name="anotherPerson",
        properties={"name": name("person")["name"], "age": param("age")},
    )
    return (
        match(person)
        .where(person["name"] != None)  # noqa: E711
        .create(another)
        .build()
    )


def create_person_from_parameter_map() -> Statement:
    """Create a person from a whole-map parameter."""
    return create(node("Person", name="n", properties=param("props"))).returning("n").build()


def create_person_then_patch_properties() -> Statement:
    """Create an empty node and set its whole property map from an unwound row."""
    return unwind(param("props"), name("map")).create(node(name="n")).set_(assign(name("n"), name("map"))).build()


def create_dynamic_labelled_film() -> Statement:
    """Create a film with dynamic labels and a dynamic relationship type, then read them back."""
    greta = node(dynamic_label(param("nodeLabels")), name="greta", properties={"name": "Greta Gerwig"})
    relationship = node(name="greta").relationship_to(
        node("Movie", name="m", properties={"title": name("movieTitle")}),
        dynamic_label(param("relType")),
        name="rel",
    )
    return (
        create(greta)
        .with_(name("greta"))
        .unwind(param("movies"), name("movieTitle"))
        .create(relationship)
        .returning(
            greta["name"].alias("name"),
            fn("labels", name("greta")).alias("labels"),
            type_(name("rel")).alias("relType"),
            fn("collect", name("m")["title"]).alias("movies"),
        )
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/create#create_two_people": create_two_people,
    "clauses/create#create_credited_film": create_credited_film,
    "clauses/create#create_two_identical_people": create_two_identical_people,
    "clauses/create#merge_two_identical_people": merge_two_identical_people,
    "clauses/create#create_film_from_matched_people": create_film_from_matched_people,
    "clauses/create#create_path_with_two_films": create_path_with_two_films,
    "clauses/create#create_person_from_filtered_name": create_person_from_filtered_name,
    "clauses/create#create_person_from_parameter_map": create_person_from_parameter_map,
    "clauses/create#create_person_then_patch_properties": create_person_then_patch_properties,
    "clauses/create#create_dynamic_labelled_film": create_dynamic_labelled_film,
}
