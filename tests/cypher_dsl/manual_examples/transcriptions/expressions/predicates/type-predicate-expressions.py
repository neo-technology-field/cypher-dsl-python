"""Public-DSL transcriptions for the type predicate statements in the Cypher Manual.

Each transcription returns a finalised statement. The page also shows closed unions and
parametrised or postfix type names, which the transcriptions refuse.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    create,
    is_not_type,
    is_type,
    lit,
    match,
    name,
    node,
    param,
    returning,
    unwind,
)


def integer_type() -> Statement:
    """Test each unwound value against the integer type."""
    value = name("val")
    return (
        unwind(lit([42, True, "abc", None]), value)
        .returning(value, is_type(value, "INTEGER").alias("isInteger"))
        .build()
    )


def not_string_type() -> Statement:
    """Test each unwound value against the negated string type."""
    value = name("val")
    return (
        unwind(lit([42, True, "abc", None]), value)
        .returning(value, is_not_type(value, "STRING").alias("notString"))
        .build()
    )


def boolean_type_of_null() -> Statement:
    """Test null with and without the non-nullable form."""
    return returning(
        is_type(lit(None), "BOOLEAN").alias("isBoolean"),
        is_type(lit(None), "BOOLEAN", not_null=True).alias("isNotNullBoolean"),
    ).build()


def date_type_of_arithmetic() -> Statement:
    """Test an arithmetic expression with and without the non-nullable form."""
    value = lit(None) + 1
    return returning(
        is_not_type(value, "DATE").alias("isNotDate"),
        is_not_type(value, "DATE", not_null=True).alias("isNotNotNullDate"),
    ).build()


def null_type() -> Statement:
    """Test null against the null type."""
    return returning(is_type(lit(None), "NULL").alias("isNull")).build()


def setup_example_graph() -> Statement:
    """Create the people the type filter queries."""
    return create(
        node("Person", properties={"name": "Alice", "age": 18}),
        node("Person", properties={"name": "Bob", "age": "20"}),
        node("Person", properties={"name": "Charlie", "age": 21}),
    ).build()


def integer_age_filter() -> Statement:
    """Keep the people whose age holds an integer and exceeds eighteen."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(is_type(person["age"], "INTEGER") & (person["age"] > 18))
        .returning(person["name"].alias("name"), person["age"].alias("age"))
        .build()
    )


def integer_parameter() -> Statement:
    """Test a parameter against the integer type."""
    return returning(is_type(param("int16param"), "INTEGER").alias("isInteger")).build()


def any_and_nothing_types() -> Statement:
    """Test one value against the ANY and NOTHING types."""
    return returning(
        is_type(lit(42), "ANY").alias("isOfTypeAny"),
        is_type(lit(42), "NOTHING").alias("isOfTypeNothing"),
    ).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "expressions/predicates/type-predicate-expressions#integer_type": integer_type,
    "expressions/predicates/type-predicate-expressions#not_string_type": not_string_type,
    "expressions/predicates/type-predicate-expressions#boolean_type_of_null": boolean_type_of_null,
    "expressions/predicates/type-predicate-expressions#date_type_of_arithmetic": date_type_of_arithmetic,
    "expressions/predicates/type-predicate-expressions#null_type": null_type,
    "expressions/predicates/type-predicate-expressions#setup_example_graph": setup_example_graph,
    "expressions/predicates/type-predicate-expressions#integer_age_filter": integer_age_filter,
    "expressions/predicates/type-predicate-expressions#integer_parameter": integer_parameter,
    "expressions/predicates/type-predicate-expressions#any_and_nothing_types": any_and_nothing_types,
}
