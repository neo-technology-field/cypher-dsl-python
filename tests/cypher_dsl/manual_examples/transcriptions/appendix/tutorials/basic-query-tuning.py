"""Public-DSL transcriptions for the basic query tuning tutorial statements in the Cypher Manual.

Each transcription returns a finalised statement. The page is mostly a narrative around loading
CSV files, so only the queries that look up a node carry a transcription.
"""

from collections.abc import Callable

from cypher_dsl import Statement, call_procedure, match, node


def tom_hanks_by_name() -> Statement:
    """Match a node with the given name, without naming its label."""
    return match(node(properties={"name": "Tom Hanks"}, name="p")).returning("p").build()


def tom_hanks_by_label() -> Statement:
    """Match the Person node named Tom Hanks."""
    return match(node("Person", properties={"name": "Tom Hanks"}, name="p")).returning("p").build()


def tom_hanks_by_label_again() -> Statement:
    """Match the Person node named Tom Hanks, as the page repeats it after the index."""
    return match(node("Person", properties={"name": "Tom Hanks"}, name="p")).returning("p").build()


def await_indexes() -> Statement:
    """Call the procedure that waits for index population."""
    return call_procedure("db.awaitIndexes").build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "appendix/tutorials/basic-query-tuning#tom_hanks_by_name": tom_hanks_by_name,
    "appendix/tutorials/basic-query-tuning#tom_hanks_by_label": tom_hanks_by_label,
    "appendix/tutorials/basic-query-tuning#tom_hanks_by_label_again": tom_hanks_by_label_again,
    "appendix/tutorials/basic-query-tuning#await_indexes": await_indexes,
}
