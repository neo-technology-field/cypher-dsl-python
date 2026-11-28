"""Public-DSL transcriptions for the lists page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/values-and-types/lists.json``; these transcriptions do not restate it. The page
builds list literals, list indexing and a list property write. A slice range is syntax the
transcriptions do not emit, so those entries carry no transcription.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    assign,
    create,
    fn,
    list_,
    name,
    node,
    returning,
    with_,
)


def integer_list() -> Statement:
    """Return a ten-element list of consecutive integers."""
    return returning(list_(*range(10)).alias("list")).build()


def mixed_list() -> Statement:
    """Return a list holding a number, a string, a float and null."""
    return returning(list_(0, "hello", 3.14, None).alias("list")).build()


def index_from_with() -> Statement:
    """Bind a list with WITH and return its third element."""
    return with_(list_(5, 1, 7).alias("list")).returning(name("list")[2]).build()


def positive_index() -> Statement:
    """Return the element at index 3 of a range."""
    return returning(fn("range", 0, 10)[3].alias("element")).build()


def negative_index() -> Statement:
    """Return the third element from the end of a range."""
    return returning(fn("range", 0, 10)[-3].alias("element")).build()


def out_of_range_index() -> Statement:
    """Return the element at index 15 of a range, which lies past its end."""
    return returning(fn("range", 0, 10)[15].alias("list")).build()


def list_property() -> Statement:
    """Create a node and write a list of integers to one of its properties."""
    labelled = node("Label", name="n")
    return (
        create(labelled)
        .set_(assign(labelled["listProperty"], list_(1, 2, 3)))
        .returning(labelled["listProperty"].alias("homogenousListProperty"))
        .build()
    )


def heterogeneous_list_property() -> Statement:
    """Create a node and write a list of mixed values to one of its properties."""
    labelled = node("Label", name="n")
    return (
        create(labelled)
        .set_(assign(labelled["listProperty"], list_(1, "hello", 0.45, fn("date"))))
        .returning(labelled["listProperty"].alias("heterogenousListProperty"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "values-and-types/lists#integer_list": integer_list,
    "values-and-types/lists#mixed_list": mixed_list,
    "values-and-types/lists#index_from_with": index_from_with,
    "values-and-types/lists#positive_index": positive_index,
    "values-and-types/lists#negative_index": negative_index,
    "values-and-types/lists#out_of_range_index": out_of_range_index,
    "values-and-types/lists#list_property": list_property,
    "values-and-types/lists#heterogeneous_list_property": heterogeneous_list_property,
}
