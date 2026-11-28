"""Public-DSL transcriptions for the FOR page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page contrasts FOR with UNWIND, and only the
UNWIND form has a transcription.
"""

from collections.abc import Callable

from cypher_dsl import Statement, lit, name, unwind


def unwind_with_null() -> Statement:
    """Turn a list holding null into rows and project each row with a constant."""
    return unwind(lit([1, 2, 3, None]), name("x")).returning(name("x"), lit("val").alias("y")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/for#unwind_with_null": unwind_with_null,
}
