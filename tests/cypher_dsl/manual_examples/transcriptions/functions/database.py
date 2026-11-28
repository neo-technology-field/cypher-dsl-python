"""Public-DSL transcriptions for the database functions page in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/functions/database.json``; these transcriptions do not restate it.
"""

from collections.abc import Callable

from cypher_dsl import Statement, fn, lit, name, with_


def element_id_name() -> Statement:
    """Resolve a node name from an element identifier bound by WITH."""
    element_id = "2:efc7577d-022a-107c-a736-dbcdfc189c03:0"
    eid = name("eid")
    return with_(lit(element_id).alias("eid")).returning(fn("db.nameFromElementId", eid).alias("name")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "functions/database#element_id_name": element_id_name,
}
