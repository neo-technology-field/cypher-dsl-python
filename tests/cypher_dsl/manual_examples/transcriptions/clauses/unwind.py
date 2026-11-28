"""Public-DSL transcriptions for the UNWIND page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page covers literal, nested, empty and null
sources and ends with a MERGE that consumes the unwound rows.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    case,
    case_when,
    fn,
    lit,
    name,
    node,
    param,
    unwind,
    with_,
)


def unwind_with_null() -> Statement:
    """Turn a list holding null into rows and project each row with a constant."""
    return unwind(lit([1, 2, 3, None]), name("x")).returning(name("x"), lit("val").alias("y")).build()


def unwind_then_deduplicate() -> Statement:
    """Collect the distinct elements of an unwound list."""
    value = name("x")
    return (
        with_(lit([1, 1, 2, 2]).alias("coll"))
        .unwind(name("coll"), value)
        .with_(value)
        .distinct()
        .returning(fn("collect", value).alias("setOfVals"))
        .build()
    )


def unwind_a_concatenated_list() -> Statement:
    """Unwind the concatenation of two lists."""
    return (
        with_(lit([1, 2]).alias("a"), lit([3, 4]).alias("b"))
        .unwind(name("a") + name("b"), name("x"))
        .returning(name("x"))
        .build()
    )


def unwind_nested_lists() -> Statement:
    """Unwind a nested list twice to reach the inner values."""
    return (
        with_(lit([[1, 2], [3, 4], 5]).alias("nested"))
        .unwind(name("nested"), name("x"))
        .unwind(name("x"), name("y"))
        .returning(name("y"))
        .build()
    )


def unwind_empty_list() -> Statement:
    """Unwind an empty list, which produces no rows."""
    return unwind(lit([]), name("empty")).returning(lit("literal_that_is_not_returned")).build()


def unwind_case_expression() -> Statement:
    """Unwind a list that a CASE expression supplies."""
    source = case(case_when(name("list") == lit([]), lit([None])), else_=name("list"))
    return with_(lit([]).alias("list")).unwind(source, name("emptylist")).returning(name("emptylist")).build()


def unwind_null() -> Statement:
    """Unwind a null, which produces one row holding null."""
    return unwind(lit(None), name("x")).returning(name("x"), lit("some_literal")).build()


def merge_years_and_events() -> Statement:
    """Merge one year and one event per unwound event."""
    event = name("event")
    year = node("Year", name="y", properties={"year": event["year"]})
    created = node("Event", name="e", properties={"id": event["id"]})
    return (
        unwind(param("events"), event)
        .merge(year)
        .merge(node(name="y").relationship_from(created, "IN"))
        .returning(created["id"].alias("x"))
        .order_by("x")
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/unwind#unwind_with_null": unwind_with_null,
    "clauses/unwind#unwind_then_deduplicate": unwind_then_deduplicate,
    "clauses/unwind#unwind_a_concatenated_list": unwind_a_concatenated_list,
    "clauses/unwind#unwind_nested_lists": unwind_nested_lists,
    "clauses/unwind#unwind_empty_list": unwind_empty_list,
    "clauses/unwind#unwind_case_expression": unwind_case_expression,
    "clauses/unwind#unwind_null": unwind_null,
    "clauses/unwind#merge_years_and_events": merge_years_and_events,
}
