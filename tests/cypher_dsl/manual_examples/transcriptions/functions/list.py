"""Public-DSL transcriptions for the list functions page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/functions/list.json``; these transcriptions do not restate it. The ``coll.*``
calls are built through ``fn``, which the library uses for every function name it does not
model itself.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    create,
    fn,
    list_,
    lit,
    map_,
    match,
    name,
    node,
    path_phrase,
    reduce,
    returning,
    with_,
)


def setup_example_graph() -> Statement:
    """Create the people and relationships the list function examples query."""
    alice = node("Developer", name="alice", properties={"name": "Alice", "age": 38, "eyes": "Brown"})
    bob = node("Administrator", name="bob", properties={"name": "Bob", "age": 25, "eyes": "Blue"})
    charlie = node("Administrator", name="charlie", properties={"name": "Charlie", "age": 53, "eyes": "Green"})
    daniel = node("Administrator", name="daniel", properties={"name": "Daniel", "age": 54, "eyes": "Brown"})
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


def distinct_values() -> Statement:
    """Remove duplicate values from a list while keeping the first occurrence."""
    return returning(fn("coll.distinct", lit([1, 3, 2, 4, 2, 3, 1]))).build()


def distinct_values_of_mixed_types() -> Statement:
    """Remove duplicate values from a list that also holds booleans and null."""
    return returning(fn("coll.distinct", lit([1, True, True, None, "a", False, True, 1, None]))).build()


def flatten_to_depth() -> Statement:
    """Flatten a nested list to the given depth."""
    return returning(fn("coll.flatten", lit(["a", ["b", ["c"]]]), 2)).build()


def flatten_completely() -> Statement:
    """Flatten a nested list with no depth limit."""
    return returning(fn("coll.flatten", lit(["a", ["b", ["c"]]]))).build()


def index_of_present_value() -> Statement:
    """Return the index of the first occurrence of a value in a list."""
    return returning(fn("coll.indexOf", lit(["a", "b", "c", "c"]), "c")).build()


def index_of_absent_value() -> Statement:
    """Return the index of a value that does not appear in the list."""
    return returning(fn("coll.indexOf", lit([1, "b", False]), 4.3)).build()


def insert_value() -> Statement:
    """Insert a value into a list at the given index."""
    return returning(fn("coll.insert", lit([True, "a", 1, 5.4]), 1, False)).build()


def max_value() -> Statement:
    """Return the largest value in a list of mixed types."""
    return returning(fn("coll.max", lit([True, "a", 1, 5.4]))).build()


def min_value() -> Statement:
    """Return the smallest value in a list of mixed types."""
    return returning(fn("coll.min", lit([True, "a", 1, 5.4]))).build()


def remove_value() -> Statement:
    """Remove the given value from a list."""
    return returning(fn("coll.remove", lit([True, "a", 1, 5.4]), 1)).build()


def sort_list() -> Statement:
    """Sort a list of mixed types."""
    return returning(fn("coll.sort", lit([True, "a", 1, 2]))).build()


def keys_of_node() -> Statement:
    """Return the property names of Alice."""
    alice = node(name="a")
    return match(alice).where(alice["name"] == "Alice").returning(fn("keys", alice)).build()


def labels_of_node() -> Statement:
    """Return the labels of Alice."""
    alice = node(name="a")
    return match(alice).where(alice["name"] == "Alice").returning(fn("labels", alice)).build()


def nodes_of_path() -> Statement:
    """Return the nodes on the path from Alice to Eskil."""
    path = name("p")
    walked = node(name="a").relationship_to(node(name="b")).relationship_to(node(name="c"))
    return (
        match(path_phrase(walked, variable=path))
        .where((name("a")["name"] == "Alice") & (name("c")["name"] == "Eskil"))
        .returning(fn("nodes", path))
        .build()
    )


def range_lists() -> Statement:
    """Build ranges with the default step, a positive step and a negative step."""
    return returning(fn("range", 0, 10), fn("range", 2, 18, 3), fn("range", 0, 5, -1)).build()


def reduce_total_age() -> Statement:
    """Sum the age of every node on the path from Alice through Bob to Daniel."""
    path = name("p")
    walked = node(name="a").relationship_to(node(name="b")).relationship_to(node(name="c"))
    total = reduce(name("totalAge"), 0, name("n"), fn("nodes", path), name("totalAge") + name("n")["age"])
    return (
        match(path_phrase(walked, variable=path))
        .where((name("a")["name"] == "Alice") & (name("b")["name"] == "Bob") & (name("c")["name"] == "Daniel"))
        .returning(total.alias("reduction"))
        .build()
    )


def relationships_of_path() -> Statement:
    """Return the relationships on the path from Alice to Eskil."""
    path = name("p")
    walked = node(name="a").relationship_to(node(name="b")).relationship_to(node(name="c"))
    return (
        match(path_phrase(walked, variable=path))
        .where((name("a")["name"] == "Alice") & (name("c")["name"] == "Eskil"))
        .returning(fn("relationships", path))
        .build()
    )


def reverse_list() -> Statement:
    """Reverse a list bound by WITH."""
    ids = name("ids")
    return with_(lit([4923, "abc", 521, None, 487]).alias("ids")).returning(fn("reverse", ids)).build()


def liked_colours_and_tail() -> Statement:
    """Return Eskil's colour list and the same list without its first entry."""
    eskil = node(name="a")
    return (
        match(eskil)
        .where(eskil["name"] == "Eskil")
        .returning(eskil["likedColors"], fn("tail", eskil["likedColors"]))
        .build()
    )


def to_boolean_list() -> Statement:
    """Convert a null, a list of nulls and a mixed list to a list of booleans."""
    return returning(
        fn("toBooleanList", lit(None)).alias("noList"),
        fn("toBooleanList", lit([None, None])).alias("nullsInList"),
        fn("toBooleanList", lit(["a string", True, "false", None, ["A", "B"]])).alias("mixedList"),
    ).build()


def to_float_list() -> Statement:
    """Convert a null, a list of nulls and a mixed list to a list of floats."""
    return returning(
        fn("toFloatList", lit(None)).alias("noList"),
        fn("toFloatList", lit([None, None])).alias("nullsInList"),
        fn("toFloatList", lit(["a string", 2.5, "3.14159", None, ["A", "B"]])).alias("mixedList"),
    ).build()


def to_integer_list() -> Statement:
    """Convert a null, a list of nulls and a mixed list to a list of integers."""
    return returning(
        fn("toIntegerList", lit(None)).alias("noList"),
        fn("toIntegerList", lit([None, None])).alias("nullsInList"),
        fn("toIntegerList", lit(["a string", 2, "5", None, ["A", "B"]])).alias("mixedList"),
    ).build()


def to_string_list() -> Statement:
    """Convert a null, a list of nulls and a mixed list, including a date, to a list of strings."""
    dated = fn("date", map_({"year": 1955, "month": 11, "day": 5}))
    return returning(
        fn("toStringList", lit(None)).alias("noList"),
        fn("toStringList", lit([None, None])).alias("nullsInList"),
        fn("toStringList", list_("already a string", 2, dated, None, ["A", "B"])).alias("mixedList"),
    ).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "functions/list#setup_example_graph": setup_example_graph,
    "functions/list#distinct_values": distinct_values,
    "functions/list#distinct_values_of_mixed_types": distinct_values_of_mixed_types,
    "functions/list#flatten_to_depth": flatten_to_depth,
    "functions/list#flatten_completely": flatten_completely,
    "functions/list#index_of_present_value": index_of_present_value,
    "functions/list#index_of_absent_value": index_of_absent_value,
    "functions/list#insert_value": insert_value,
    "functions/list#max_value": max_value,
    "functions/list#min_value": min_value,
    "functions/list#remove_value": remove_value,
    "functions/list#sort_list": sort_list,
    "functions/list#keys_of_node": keys_of_node,
    "functions/list#labels_of_node": labels_of_node,
    "functions/list#nodes_of_path": nodes_of_path,
    "functions/list#range_lists": range_lists,
    "functions/list#reduce_total_age": reduce_total_age,
    "functions/list#relationships_of_path": relationships_of_path,
    "functions/list#reverse_list": reverse_list,
    "functions/list#liked_colours_and_tail": liked_colours_and_tail,
    "functions/list#to_boolean_list": to_boolean_list,
    "functions/list#to_float_list": to_float_list,
    "functions/list#to_integer_list": to_integer_list,
    "functions/list#to_string_list": to_string_list,
}
