"""Public-DSL transcriptions for the ordering, equality and comparison page statements in
the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/values-and-types/ordering-equality-comparison.json``; these transcriptions do not
restate it. The page unwinds one list of mixed types so its output can be ordered.
"""

from collections.abc import Callable

from cypher_dsl import Statement, fn, list_, map_, name, with_


def ordering_a_list_of_mixed_values() -> Statement:
    """Unwind a list of mixed types and return the same rows ordered by the element."""
    values = name("values")
    mixed = list_(42, "hello", None, True, map_({"name": "Alice"}), list_(1, 2, 3), fn("date", "2024-02-10"))
    return with_(mixed.alias("v")).unwind(name("v"), values).returning(values).order_by(values).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "values-and-types/ordering-equality-comparison#ordering_a_list_of_mixed_values": (ordering_a_list_of_mixed_values),
}
