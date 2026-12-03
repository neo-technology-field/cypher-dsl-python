"""Public-DSL transcriptions for the scalar function page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/functions/scalar.json``; these transcriptions do not restate it. An example
that sets up the manual's graph gets a transcription too, because it is an ordinary query the
library builds.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    create,
    element_id,
    fn,
    length,
    list_,
    lit,
    match,
    name,
    node,
    path_phrase,
    pattern_comprehension,
    raw,
    returning,
    unwind,
)


def setup_example_graph() -> Statement:
    """Create the people and knowledge relationships the scalar examples query."""
    alice = node("Developer", name="alice", properties={"name": "Alice", "age": 38, "eyes": "Brown"})
    bob = node("Administrator", name="bob", properties={"name": "Bob", "age": 25, "eyes": "Blue"})
    charlie = node("Administrator", name="charlie", properties={"name": "Charlie", "age": 53, "eyes": "Green"})
    daniel = node("Adminstrator", name="daniel", properties={"name": "Daniel", "age": 54, "eyes": "Brown"})
    eskil = node(
        "Designer",
        name="eskil",
        properties={"name": "Eskil", "age": 41, "eyes": "blue", "likedColors": ["Pink", "Yellow", "Black"]},
    )
    return create(
        alice,
        bob,
        charlie,
        daniel,
        eskil,
        alice.relationship_to(bob, "KNOWS"),
        alice.relationship_to(charlie, "KNOWS"),
        bob.relationship_to(daniel, "KNOWS"),
        charlie.relationship_to(daniel, "KNOWS"),
        bob.relationship_to(eskil, "MARRIED"),
    ).build()


def cardinality_of_list() -> Statement:
    """Return the number of elements in a list literal."""
    return returning(fn("cardinality", lit([1, 2, 3])).alias("result")).build()


def cardinality_of_map() -> Statement:
    """Return the size of a map literal and compare it with the size of its keys."""
    counted = fn("cardinality", lit({"a": 1, "b": 2}))
    compared = counted == fn("size", fn("keys", lit({"a": 1, "b": 2})))
    return returning(counted.alias("result"), compared.alias("sameAsSizeKeys")).build()


def cardinality_of_path() -> Statement:
    """Compare the cardinality of a path with its length."""
    developer = node("Developer", name="a")
    administrator = node("Administrator", name="b")
    walked = developer.relationship_to(administrator, "KNOWS")
    path = name("p")
    return (
        match(path_phrase(walked, variable=path))
        .where((developer["name"] == "Alice") & (administrator["name"] == "Bob"))
        .returning(fn("cardinality", path).alias("cardinality"), length(path).alias("length"))
        .build()
    )


def char_length_of_string() -> Statement:
    """Return the character length of a string literal."""
    return returning(fn("char_length", "Alice")).build()


def character_length_of_string() -> Statement:
    """Return the character length of a string literal through the longer alias."""
    return returning(fn("character_length", "Alice")).build()


def coalesce_hair_colour_or_eyes() -> Statement:
    """Return the first non-null of a person's hair colour and eye colour."""
    person = node(name="a")
    return (
        match(person)
        .where(person["name"] == "Alice")
        .returning(fn("coalesce", person["hairColor"], person["eyes"]))
        .build()
    )


def element_id_of_node() -> Statement:
    """Return the element identifier of every developer."""
    developer = node("Developer", name="n")
    return match(developer).returning(element_id(developer)).build()


def element_id_of_relationship() -> Statement:
    """Return the element identifier of every relationship to a developer."""
    relationship = node("Developer").relationship_with(node(), name="r")
    return match(relationship).returning(element_id(name("r"))).build()


def end_node_of_relationship() -> Statement:
    """Return the end node of every relationship from a developer."""
    developer = node("Developer", name="x")
    relationship = developer.relationship_with(node(), name="r")
    return match(relationship).returning(fn("endNode", name("r"))).build()


def head_of_liked_colours() -> Statement:
    """Return the first liked colour of Eskil."""
    person = node(name="a")
    return (
        match(person)
        .where(person["name"] == "Eskil")
        .returning(person["likedColors"], fn("head", person["likedColors"]))
        .build()
    )


def id_of_node() -> Statement:
    """Return the numeric identifier of every node."""
    person = node(name="a")
    return match(person).returning(fn("id", person)).build()


def last_of_liked_colours() -> Statement:
    """Return the last liked colour of Eskil."""
    person = node(name="a")
    return (
        match(person)
        .where(person["name"] == "Eskil")
        .returning(person["likedColors"], fn("last", person["likedColors"]))
        .build()
    )


def length_of_path() -> Statement:
    """Return the length of the path from Alice through two relationships."""
    first = node(name="a")
    second = node(name="b")
    third = node(name="c")
    path = name("p")
    walked = first.relationship_to(second).relationship_to(third)
    return match(path_phrase(walked, variable=path)).where(first["name"] == "Alice").returning(length(path)).build()


def path_length_function() -> Statement:
    """Return the length of the path from Alice through two relationships by function name."""
    first = node(name="a")
    second = node(name="b")
    third = node(name="c")
    path = name("p")
    walked = first.relationship_to(second).relationship_to(third)
    return (
        match(path_phrase(walked, variable=path))
        .where(first["name"] == "Alice")
        .returning(fn("path_length", path))
        .build()
    )


def null_if_equal() -> Statement:
    """Return null when both arguments are equal numbers."""
    return returning(fn("nullIf", 4, 4)).build()


def null_if_different() -> Statement:
    """Return null when both arguments are equal strings."""
    return returning(fn("nullIf", "abc", "def")).build()


def coalesce_null_if_eye_colour() -> Statement:
    """Return Hazel in place of a Brown eye colour."""
    person = node(name="a")
    return (
        match(person)
        .returning(
            person["name"].alias("name"),
            fn("coalesce", fn("nullIf", person["eyes"], "Brown"), "Hazel").alias("eyeColor"),
        )
        .build()
    )


def properties_of_created_node() -> Statement:
    """Create a person and return their property map."""
    person = node("Person", name="p", properties={"name": "Stefan", "city": "Berlin"})
    return create(person).returning(fn("properties", person)).build()


def random_uuid() -> Statement:
    """Return a random UUID."""
    return returning(fn("randomUUID").alias("uuid")).build()


def size_of_list() -> Statement:
    """Return the number of elements in a list of strings."""
    return returning(fn("size", lit(["Alice", "Bob"]))).build()


def size_of_property() -> Statement:
    """Return the length of each name longer than six characters."""
    person = node(name="a")
    return match(person).where(fn("size", person["name"]) > 6).returning(fn("size", person["name"])).build()


def size_of_vector() -> Statement:
    """Return the size of an INTEGER8 vector."""
    return returning(fn("size", fn("vector", lit([1, 2, 3]), 3, raw("INTEGER8"))).alias("size")).build()


def start_node_of_relationship() -> Statement:
    """Return the start node of every relationship from a developer."""
    developer = node("Developer", name="x")
    relationship = developer.relationship_with(node(), name="r")
    return match(relationship).returning(fn("startNode", name("r"))).build()


def timestamp() -> Statement:
    """Return the current timestamp in milliseconds."""
    return returning(fn("timestamp")).build()


def to_boolean() -> Statement:
    """Convert a string and a number to booleans."""
    return returning(fn("toBoolean", "true"), fn("toBoolean", "not a boolean"), fn("toBoolean", 0)).build()


def to_boolean_or_null() -> Statement:
    """Convert a string and numbers to booleans, returning null for the invalid inputs."""
    return returning(
        fn("toBooleanOrNull", "true"),
        fn("toBooleanOrNull", "not a boolean"),
        fn("toBooleanOrNull", 0),
        fn("toBooleanOrNull", 1.5),
    ).build()


def to_float() -> Statement:
    """Convert a string to a float, returning null for the invalid input."""
    return returning(fn("toFloat", "11.5"), fn("toFloat", "not a number")).build()


def to_float_or_null() -> Statement:
    """Convert a string and a boolean to floats, returning null for the invalid inputs."""
    return returning(
        fn("toFloatOrNull", "11.5"),
        fn("toFloatOrNull", "not a number"),
        fn("toFloatOrNull", True),
    ).build()


def to_integer() -> Statement:
    """Convert a string and a boolean to integers."""
    return returning(fn("toInteger", "42"), fn("toInteger", "not a number"), fn("toInteger", True)).build()


def to_integer_or_null() -> Statement:
    """Convert values to integers, returning null for the invalid inputs."""
    return returning(
        fn("toIntegerOrNull", "42"),
        fn("toIntegerOrNull", "not a number"),
        fn("toIntegerOrNull", True),
        fn("toIntegerOrNull", lit(["A", "B", "C"])),
    ).build()


def type_of_relationship() -> Statement:
    """Return the type of every relationship out of Alice."""
    person = node(name="n")
    relationship = person.relationship_to(node(), name="r")
    return match(relationship).where(person["name"] == "Alice").returning(fn("type", name("r"))).build()


def value_type() -> Statement:
    """Return the type name of each value in a mixed list."""
    values = list_("abc", 1, 2.0, True, list_(fn("date")))
    return unwind(values, name("value")).returning(fn("valueType", name("value")).alias("result")).build()


def size_of_pattern_comprehension() -> Statement:
    """Count the two-step paths from Alice with a pattern comprehension."""
    alice = node(name="a")
    path = name("p")
    chain = alice.relationship_to(node()).relationship_to(node())
    comprehension = pattern_comprehension(path_phrase(chain, variable=path), path)
    return match(alice).where(alice["name"] == "Alice").returning(fn("size", comprehension).alias("fof")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "functions/scalar#setup_example_graph": setup_example_graph,
    "functions/scalar#cardinality_of_list": cardinality_of_list,
    "functions/scalar#cardinality_of_map": cardinality_of_map,
    "functions/scalar#cardinality_of_path": cardinality_of_path,
    "functions/scalar#char_length_of_string": char_length_of_string,
    "functions/scalar#character_length_of_string": character_length_of_string,
    "functions/scalar#coalesce_hair_colour_or_eyes": coalesce_hair_colour_or_eyes,
    "functions/scalar#element_id_of_node": element_id_of_node,
    "functions/scalar#element_id_of_relationship": element_id_of_relationship,
    "functions/scalar#end_node_of_relationship": end_node_of_relationship,
    "functions/scalar#head_of_liked_colours": head_of_liked_colours,
    "functions/scalar#id_of_node": id_of_node,
    "functions/scalar#last_of_liked_colours": last_of_liked_colours,
    "functions/scalar#length_of_path": length_of_path,
    "functions/scalar#path_length_function": path_length_function,
    "functions/scalar#null_if_equal": null_if_equal,
    "functions/scalar#null_if_different": null_if_different,
    "functions/scalar#coalesce_null_if_eye_colour": coalesce_null_if_eye_colour,
    "functions/scalar#properties_of_created_node": properties_of_created_node,
    "functions/scalar#random_uuid": random_uuid,
    "functions/scalar#size_of_list": size_of_list,
    "functions/scalar#size_of_property": size_of_property,
    "functions/scalar#size_of_vector": size_of_vector,
    "functions/scalar#start_node_of_relationship": start_node_of_relationship,
    "functions/scalar#timestamp": timestamp,
    "functions/scalar#to_boolean": to_boolean,
    "functions/scalar#to_boolean_or_null": to_boolean_or_null,
    "functions/scalar#to_float": to_float,
    "functions/scalar#to_float_or_null": to_float_or_null,
    "functions/scalar#to_integer": to_integer,
    "functions/scalar#to_integer_or_null": to_integer_or_null,
    "functions/scalar#type_of_relationship": type_of_relationship,
    "functions/scalar#value_type": value_type,
    "functions/scalar#size_of_pattern_comprehension": size_of_pattern_comprehension,
}
