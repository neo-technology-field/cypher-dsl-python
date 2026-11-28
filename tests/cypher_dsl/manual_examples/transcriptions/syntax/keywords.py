"""Public-DSL transcriptions for the syntax/keywords page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/syntax/keywords.json``; these transcriptions do not restate it. The page shows
that a keyword is usable as a name, so the renderer quotes the name ``true`` and the
comparison ignores the backticks around a plain identifier.
"""

from collections.abc import Callable

from cypher_dsl import Statement, lit, name, with_


def true_as_variable() -> Statement:
    """Project 123 as a variable named after the keyword ``true``."""
    return with_(lit(123).alias("true")).returning(name("true").alias("x")).build()


def quoted_true_as_variable() -> Statement:
    """Project 123 as ``true`` and refer to it with the upstream backticked spelling."""
    return with_(lit(123).alias("true")).returning(name("true").alias("x")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "syntax/keywords#true_as_variable": true_as_variable,
    "syntax/keywords#quoted_true_as_variable": quoted_true_as_variable,
}
