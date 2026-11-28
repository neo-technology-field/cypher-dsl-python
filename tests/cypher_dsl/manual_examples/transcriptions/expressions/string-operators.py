"""Public-DSL transcriptions for the string operator statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/expressions/string-operators.json``; these transcriptions do not restate it.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    assign,
    concat,
    create,
    fn,
    list_comprehension,
    lit,
    name,
    node,
    reduce,
    returning,
    unwind,
    with_,
)


def concatenate_string_and_number_with_plus() -> Statement:
    """Concatenate a string literal and an integer with the addition operator."""
    return returning((lit("The number is: ") + 42).alias("result")).build()


def concatenation_operators() -> Statement:
    """Concatenate two string literals with the ``||`` operator and the addition operator."""
    return returning(
        concat(lit("Neo"), lit("4j")).alias("result1"),
        (lit("Neo") + lit("4j")).alias("result2"),
    ).build()


def concatenate_with_converted_number() -> Statement:
    """Concatenate a string literal with an integer converted to a string."""
    return returning(concat(lit("The number is: "), fn("toString", 42)).alias("result")).build()


def concatenate_with_and_without_separator() -> Statement:
    """Join two words directly and with a space between them."""
    return returning(
        concat(lit("Alpha"), lit("Beta")).alias("result1"),
        concat(concat(lit("Alpha"), " "), lit("Beta")).alias("result2"),
    ).build()


def build_full_name_from_properties() -> Statement:
    """Create a person and set a full name built from two properties."""
    person = node("Person", name="p", properties={"firstName": "Keanu", "lastName": "Reeves"})
    full_name = concat(concat(person["firstName"], " "), person["lastName"])
    return (
        create(person)
        .set_(assign(person["fullName"], full_name))
        .returning(person["fullName"].alias("fullName"))
        .build()
    )


def concatenate_greeting() -> Statement:
    """Concatenate a greeting from string literals."""
    return returning(concat(concat(lit("Hello"), ", "), lit("World")).alias("result")).build()


def build_fruit_sentence() -> Statement:
    """Concatenate a sentence from several string literals."""
    sentence = concat(
        concat(
            concat(
                concat(concat(concat(lit("My favorite fruits are: "), "apples"), ", "), "bananas"),
                ", and ",
            ),
            "oranges",
        ),
        ".",
    )
    return returning(sentence.alias("result")).build()


def fold_list_into_string() -> Statement:
    """Fold a list of words into one string with reduce and concatenation."""
    accumulator = name("acc")
    item = name("item")
    return (
        with_(lit(["Neo", "4j"]).alias("list"))
        .returning(reduce(accumulator, "", item, name("list"), concat(accumulator, item)).alias("result"))
        .build()
    )


def fold_list_with_separator() -> Statement:
    """Fold the tail of a list into one string, starting from its head."""
    accumulator = name("acc")
    item = name("item")
    values = name("list")
    fold = reduce(accumulator, fn("head", values), item, fn("tail", values), concat(concat(accumulator, ", "), item))
    return (
        with_(lit(["Apples", "Bananas", "Oranges"]).alias("list"))
        .returning(concat(concat(lit("My favorite fruits are: "), fold), ".").alias("result"))
        .build()
    )


def fold_list_skipping_null_entries() -> Statement:
    """Fold a list that holds null entries into one string."""
    accumulator = name("acc")
    item = name("item")
    values = name("list")
    fold = reduce(
        accumulator,
        fn("head", values),
        item,
        fn("tail", values),
        concat(accumulator, fn("coalesce", concat(", ", item), "")),
    )
    return (
        with_(lit(["Apples", None, "Bananas", None, "Oranges", None]).alias("list"))
        .returning(concat(concat(lit("My favorite fruits are: "), fold), ".").alias("result"))
        .build()
    )


def unwind_and_fold_lists() -> Statement:
    """Unwind lists of fruits and fold each one into a sentence."""
    accumulator = name("acc")
    item = name("item")
    values = name("list")
    fold = reduce(accumulator, fn("head", values), item, fn("tail", values), concat(concat(accumulator, ", "), item))
    return (
        unwind(lit([["Apples", "Bananas", "Oranges"], ["Pears"], []]), values)
        .returning(concat(concat(lit("My favorite fruits are: "), fn("coalesce", fold, "none")), ".").alias("result"))
        .build()
    )


def map_list_to_shouted_sentences() -> Statement:
    """Build one sentence per fruit with a list comprehension."""
    item = name("item")
    return (
        with_(lit(["Apples", "Bananas", "Oranges"]).alias("list"))
        .returning(
            list_comprehension(
                item,
                name("list"),
                result=concat(concat(lit("Eat more "), item), "!"),
            ).alias("result")
        )
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "expressions/string-operators#concatenate_string_and_number_with_plus": concatenate_string_and_number_with_plus,
    "expressions/string-operators#concatenation_operators": concatenation_operators,
    "expressions/string-operators#concatenate_with_converted_number": concatenate_with_converted_number,
    "expressions/string-operators#concatenate_with_and_without_separator": concatenate_with_and_without_separator,
    "expressions/string-operators#build_full_name_from_properties": build_full_name_from_properties,
    "expressions/string-operators#concatenate_greeting": concatenate_greeting,
    "expressions/string-operators#build_fruit_sentence": build_fruit_sentence,
    "expressions/string-operators#fold_list_into_string": fold_list_into_string,
    "expressions/string-operators#fold_list_with_separator": fold_list_with_separator,
    "expressions/string-operators#fold_list_skipping_null_entries": fold_list_skipping_null_entries,
    "expressions/string-operators#unwind_and_fold_lists": unwind_and_fold_lists,
    "expressions/string-operators#map_list_to_shouted_sentences": map_list_to_shouted_sentences,
}
